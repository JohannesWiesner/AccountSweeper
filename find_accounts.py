#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Account Finder contributors
"""AccountSweeper 0.5.0 — local, multilingual MBOX account discovery.
Python standard library only. Never connects to an email server or modifies mail.

Examples:
  python3 find_accounts.py "/path/to/All Mail" --output results
  python3 find_accounts.py INBOX "All Mail" --output results
  python3 find_accounts.py "/path/to/mailboxes/" --output results
  python3 find_accounts.py --selftest
  python3 find_accounts.py INBOX --mapping data/services.csv --output results

Custom service mappings: UTF-8 semicolon-separated CSV, columns Domain;Service.

MIT License: Permission is hereby granted, free of charge, to any person obtaining
a copy of this software and associated documentation files, to deal in the
Software without restriction, including without limitation the rights to use,
copy, modify, merge, publish, distribute, sublicense, and/or sell copies, and
to permit persons to whom the Software is furnished to do so, subject to the
following conditions: The above copyright notice and this permission notice
shall be included in all copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.
"""
import argparse
import csv
import fnmatch
import hashlib
import html
import os
import re
import stat
import sys
import unicodedata
from collections import Counter
from email import policy
from email.parser import BytesParser
from email.utils import getaddresses, parsedate_to_datetime
from pathlib import Path

from config_finder import (
    SCORES, ACCOUNT, ACTIVE, SEARCH_PATTERNS, UNSEGMENTED_LANGUAGES,
    NORMALIZE_PATTERN, HTML_EXCLUDE_PATTERN, HTML_TAG_PATTERN,
    QUOTED_REPLY_PATTERN, LIMIT, BODY_LIMIT, PREFIXES, MULTISUFFIX,
    FINDER_SHARED_DOMAINS as SHARED, LABELS, FINDER_COLUMN_ORDER,
    FINDER_OUTPUT_COLUMNS, FINDER_EXCLUDE_COLUMNS, FINDER_OUTPUT_DIRECTORY,
    MBOX_EXCLUDE_FILE_PATTERNS, MBOX_EXCLUDE_DIRECTORY_PATTERNS, MBOX_PROBE_LIMIT,
)

from utils import DOMAIN_PATTERN, select_columns

VERSION = "0.5.0"
FINDER_EXPORT_NAMES = ("account_candidates.csv", "all_sender_domains.csv", "all_domain_groups.csv")
VALID_DOMAIN = re.compile(DOMAIN_PATTERN)
# Scores are priorities, NOT probabilities.
CATEGORIES = list(SCORES)

def normalize(s):
    """Normalise text for multilingual phrase matching."""
    s = unicodedata.normalize("NFKD", s.casefold()).replace("ı","i").replace("ł","l")
    # Preserve Japanese dakuten/handakuten through NFC recomposition.
    s = "".join(c for c in s if not unicodedata.combining(c) or c in "\u3099\u309a")
    s = unicodedata.normalize("NFC",s)
    return " ".join(re.sub(NORMALIZE_PATTERN," ",s).split())

def build_patterns():
    """Build normalised search patterns from named configuration categories."""
    patterns = {cat: [] for cat in CATEGORIES}
    for lang, categories in SEARCH_PATTERNS.items():
        if not isinstance(categories, dict):
            raise ValueError(f"{lang}: Search patterns must be organised by named category.")
        for cat, phrases in categories.items():
            if cat not in patterns:
                raise ValueError(f"{lang}: Unknown search category {cat!r}.")
            if not isinstance(phrases, (list, tuple)) or any(not isinstance(x, str) for x in phrases):
                raise ValueError(f"{lang}/{cat}: Search patterns must be a list of strings.")
            parts = sorted(set(normalize(x) for x in phrases),key=len,reverse=True)
            patterns[cat].extend((lang, x if lang in UNSEGMENTED_LANGUAGES else " "+x+" ") for x in parts if x)
    return patterns
PATTERNS = build_patterns()

def match_lang(cat, padded_text):
    # Literal matching is faster than a large regex alternation for long emails.
    """Return the language of the first matching pattern in a category."""
    for lang, phrase in PATTERNS[cat]:
        if phrase in padded_text:
            return lang
    return None

PARSER = BytesParser(policy=policy.default)
# Conservative heuristic grouping: known communication subdomains only.
# Do not automatically group known shared delivery or hosting platforms.

def domain_group(domain):
    """Conservatively group known communication subdomains."""
    parts = domain.split(".")
    # Group known prefixes only; this is not a full public suffix list.
    root_size = 3 if ".".join(parts[-2:]) in MULTISUFFIX else 2
    if len(parts) <= root_size:
        return domain
    root = ".".join(parts[-root_size:])
    if root in SHARED or any(domain.endswith("."+x) for x in SHARED):
        return domain
    return root if all(p in PREFIXES for p in parts[:-root_size]) else domain

# Common RFC message header fields. A Unix envelope plus a valid header
# block is stronger evidence of MBOX than either a suffix or "From " alone.
MBOX_HEADER_FIELD = re.compile(rb"^([!-9;-~]+):")
MBOX_MESSAGE_FIELDS = {
    b"from", b"to", b"subject", b"date", b"message-id", b"received",
    b"return-path", b"mime-version", b"content-type",
}


def is_mbox_file(path):
    """Recognise a mailbox from a bounded envelope and first message header."""
    with path.open("rb") as stream:
        first = stream.readline(min(MBOX_PROBE_LIMIT, 4096))
        if not first.startswith(b"From ") or not first.endswith(b"\n"):
            return False
        remaining = MBOX_PROBE_LIMIT - len(first)
        have_field = have_message_field = False
        while remaining > 0:
            line = stream.readline(remaining)
            remaining -= len(line)
            if line in (b"\n", b"\r\n"):
                return have_message_field
            if not line.endswith(b"\n") or b"\x00" in line:
                return False
            if line.startswith((b" ", b"\t")):
                if not have_field:
                    return False
                continue
            match = MBOX_HEADER_FIELD.match(line)
            if not match:
                return False
            have_field = True
            if match.group(1).lower() in MBOX_MESSAGE_FIELDS:
                have_message_field = True
        return False


def is_link(info):
    """Identify symbolic links and Windows reparse points without following them."""
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )


def matches_exclusion(name, patterns):
    """Match case-insensitive glob patterns against a single path component."""
    return any(fnmatch.fnmatchcase(name.casefold(), p.casefold()) for p in patterns)


def discover_mbox_files(inputs):
    """Resolve explicit files and recursively find MBOX files in supplied directories."""
    if not isinstance(MBOX_PROBE_LIMIT, int) or MBOX_PROBE_LIMIT < 1024:
        raise ValueError("MBOX_PROBE_LIMIT must be an integer of at least 1024 bytes.")
    found = []
    seen = set()
    visited_dirs = set()

    def identity(path, info):
        """Use file identity where available, or a canonical path as fallback."""
        return (info.st_dev, info.st_ino) if info.st_ino else path.resolve()

    def warn(exc):
        """Warn about unreadable discovered paths without silently omitting them."""
        print(f"Warning: could not inspect {exc.filename!r}: {exc.strerror}", file=sys.stderr)

    def add_file(path, info, explicit=False):
        """Add a regular, nonempty mailbox once; reject invalid explicit files."""
        key = identity(path, info)
        if key in seen:
            return
        if not info.st_size or not is_mbox_file(path):
            if explicit:
                raise ValueError(f"Not a recognised nonempty MBOX file: {str(path)!r}")
            return
        seen.add(key)
        found.append(path)

    for supplied in inputs:
        path = supplied.expanduser()
        info = path.lstat()
        if is_link(info):
            raise ValueError(f"Symbolic links and reparse points are not followed: {str(path)!r}")
        if stat.S_ISREG(info.st_mode):
            add_file(path, info, explicit=True)
            continue
        if not stat.S_ISDIR(info.st_mode):
            raise ValueError(f"Expected a regular MBOX file or directory: {str(path)!r}")

        for root, dirs, names in os.walk(path, topdown=True, onerror=warn, followlinks=False):
            folder = Path(root)
            try:
                folder_info = folder.lstat()
                if is_link(folder_info) or not stat.S_ISDIR(folder_info.st_mode):
                    dirs[:] = []
                    continue
                key = identity(folder, folder_info)
                if key in visited_dirs:
                    dirs[:] = []
                    continue
                visited_dirs.add(key)
            except OSError as exc:
                warn(exc)
                dirs[:] = []
                continue
            allowed_dirs = []
            for name in sorted(dirs):
                if matches_exclusion(name, MBOX_EXCLUDE_DIRECTORY_PATTERNS):
                    continue
                try:
                    child_info = (folder / name).lstat()
                    if stat.S_ISDIR(child_info.st_mode) and not is_link(child_info):
                        allowed_dirs.append(name)
                except OSError as exc:
                    warn(exc)
            dirs[:] = allowed_dirs
            for name in sorted(names):
                if matches_exclusion(name, MBOX_EXCLUDE_FILE_PATTERNS):
                    continue
                candidate = folder / name
                try:
                    candidate_info = candidate.lstat()
                    if stat.S_ISREG(candidate_info.st_mode) and not is_link(candidate_info):
                        add_file(candidate, candidate_info)
                except OSError as exc:
                    warn(exc)
    if not found:
        raise ValueError("No nonempty MBOX files found in the supplied paths.")
    return found


def mbox_messages(path):
    # Read-only access. Per-message size limit; large attachments are skipped.
    """Read MBOX messages in binary mode with bounded storage and no writes."""
    with path.open("rb") as f:
        first = f.readline()
        if not first:
            return
        if not first.startswith(b"From "):
            raise ValueError(f"Not a recognised MBOX file: {path.name}")
        buf = bytearray()
        clipped = False
        for line in f:
            if line.startswith(b"From "):
                if buf:
                    yield bytes(buf), clipped
                buf.clear()
                clipped = False
            else:
                remaining = LIMIT-len(buf)
                if len(line)>remaining:
                    clipped=True
                if remaining>0:
                    buf.extend(line[:remaining])
        if buf:
            yield bytes(buf), clipped

def body_text(msg):
    # Prefer plain text; exclude attachments and embedded forwarded messages.
    """Extract bounded message text, excluding attachments and known quoted replies."""
    def parts(node):
        """Traverse relevant MIME parts, excluding embedded messages."""
        if node.get_content_disposition()=="attachment" or node.get_filename() or node.get_content_type()=="message/rfc822":
            return
        if node.is_multipart():
            for child in node.iter_parts():
                yield from parts(child)
        else:
            yield node
    textparts = [x for x in parts(msg) if x.get_content_type() in ("text/plain","text/html")]
    preferred = [x for x in textparts if x.get_content_type()=="text/plain"] or textparts
    chunks = []
    remaining = BODY_LIMIT
    for part in preferred:
        if remaining <= 0:
            break
        try:
            t = (part.get_payload(decode=True) or b"")[:remaining*8].decode(part.get_content_charset() or "utf-8","replace")
        except (ValueError,LookupError,TypeError):
            continue
        if part.get_content_type()=="text/html":
            t = re.sub(HTML_EXCLUDE_PATTERN," ",t,flags=re.I|re.S)
            t = html.unescape(re.sub(HTML_TAG_PATTERN," ",t))
        else:
            t = re.split(QUOTED_REPLY_PATTERN,t,maxsplit=1)[0]
            t = "\n".join(line for line in t.splitlines() if not line.lstrip().startswith(">"))
        chunks.append(t[:remaining])
        remaining -= min(len(t),remaining)
    return " ".join(chunks)

def sender_domain(msg):
    """Extract and validate the first usable sender domain."""
    for _, addr in getaddresses([str(x) for x in msg.get_all("From",[])]):
        if "@" in addr:
            try:
                d = addr.rsplit("@",1)[1].strip().lower().rstrip(".").encode("idna").decode("ascii")
            except UnicodeError:
                continue
            if VALID_DOMAIN.fullmatch(d):
                return d
    return None

def detect(subject,body,marketing=False):
    """Detect evidence categories, pattern languages and subject-line matches."""
    subject = " "+normalize(subject)+" "
    body = " "+normalize(body)+" "
    marketing = marketing or bool(match_lang("Newsletter",subject))
    evidence = {}
    languages = set()
    subject_hits = set()
    for cat in PATTERNS:
        match = match_lang(cat,subject)
        if match:
            evidence[cat] = SCORES[cat]
            subject_hits.add(cat)
            languages.add(match)
        else:
            match = match_lang(cat,body)
            if match:
                # The message body may contain footers or quoted information.
                score = max(1,SCORES[cat]-25)
                if marketing:
                    score=min(score,20)
                evidence[cat]=score
                languages.add(match)
    # List-Unsubscribe alone is not account evidence.
    if marketing:
        evidence.setdefault("Newsletter",5)
    # Do not treat guest orders and pure marketing as accounts.
    if "Guest order" in evidence and not subject_hits.intersection(ACCOUNT):
        for c in ("Order/invoice","Welcome"):
            if c in evidence:
                evidence[c]=min(evidence[c],10)
    return evidence, languages, subject_hits

def new_row():
    """Initialise an empty statistics record for a sender."""
    return {"n":0,"max":0,"points":{},"kat":Counter(),"strong_kat":set(),"domains":set(),"sources":set(),"langs":set(),
            "first":"","last":"","registration":"","closure":"","active":"","closure_evidence":False,"request":False}

def update(row, domain, source, date, evidence, langs, subject_hits):
    """Update the record with evidence from a single message."""
    row["n"]+=1
    row["domains"].add(domain); row["sources"].add(source); row["langs"].update(langs)
    row["max"]=max(row["max"],max(evidence.values(),default=0))
    row["kat"].update(evidence.keys())
    for k,v in evidence.items():
        row["points"][k]=max(row["points"].get(k,0),v)
    row["strong_kat"].update(subject_hits.intersection(ACCOUNT))
    if date:
        row["first"]=min(row["first"] or date,date)
        row["last"]=max(row["last"],date)
        if "Registration completed" in subject_hits:
            row["registration"]=min(row["registration"] or date,date)
        if "Account closure reported" in subject_hits:
            row["closure"]=max(row["closure"],date)
        if subject_hits.intersection(ACTIVE):
            row["active"]=max(row["active"],date)
    row["closure_evidence"] |= "Account closure reported" in evidence
    row["request"] |= "Deletion requested" in evidence

def score(row):
    # Grant a bonus for distinct account-related subject categories, not repeated newsletters.
    """Compute a priority score with a capped multi-category bonus."""
    n=len(row["strong_kat"])
    return min(100,row["max"]+min(15,max(0,n-1)*5))

def status(row):
    """Derive a conservative account status hint from the evidence."""
    if row["closure"]:
        if row["active"] and row["active"]>=row["closure"]:
            return "Conflicting account/closure evidence — review"
        return "Account closure reported — review"
    if row["closure_evidence"]:
        return "Possible deletion evidence — review"
    if row["request"]:
        return "Deletion request detected — not confirmed"
    if row["strong_kat"] & ACTIVE:
        return "Account evidence — current status unknown"
    if "Guest order" in row["kat"] and not row["strong_kat"]:
        return "Guest order — account not established"
    if not row["strong_kat"] and score(row)<25:
        return "No clear account evidence"
    return "Unverified candidate"

def analyze(paths):
    """Analyse local MBOX files, deduplicate and group messages."""
    groups, raw_domains, stats, seen = {},{},Counter(),set()
    for index,path in enumerate(paths,1):
        # Number sources to distinguish same-named files without exporting private paths.
        source = str(index)
        print(f"Reading file {index}/{len(paths)} ...",flush=True)
        for raw,clipped in mbox_messages(path):
            stats["read"]+=1
            if clipped:
                stats["clipped_messages"]+=1
            if stats["read"]%5000==0:
                print(f'{stats["read"]:,} messages read ...',flush=True)
            try:
                msg=PARSER.parsebytes(raw)
                try:
                    if int(str(msg.get("X-Mozilla-Status","0")),16)&8:
                        stats["locally_deleted"]+=1
                        continue
                except ValueError:
                    pass
                domain=sender_domain(msg)
                if not domain:
                    stats["missing_domain"]+=1
                    continue
                mid=str(msg.get("Message-ID","")).strip()
                # When Message-ID is absent, hash the available message bytes. Never export IDs.
                key=hashlib.sha256((domain+"|"+mid).encode("utf-8","replace") if mid else raw).digest()
                if key in seen:
                    stats["duplicates"]+=1
                    continue
                seen.add(key)
                subject=str(msg.get("Subject",""))
                evidence,langs,subject_hits=detect(subject,body_text(msg),bool(msg.get("List-Unsubscribe")))
                try:
                    date=parsedate_to_datetime(str(msg.get("Date",""))).date().isoformat()
                except (ValueError,TypeError,OverflowError):
                    date=""
                for data,k in ((groups,domain_group(domain)),(raw_domains,domain)):
                    update(data.setdefault(k,new_row()),domain,source,date,evidence,langs,subject_hits)
                stats["analysed"]+=1
            except Exception:
                stats["read_errors"]+=1
    return groups,raw_domains,stats

def read_labels(path):
    """Load optional user-defined domain-to-service mappings."""
    labels=dict(LABELS)
    if path:
        with path.open(encoding="utf-8-sig",newline="") as f:
            reader=csv.DictReader(f,delimiter=";")
            if not reader.fieldnames or not {"Domain","Service"}.issubset(reader.fieldnames):
                raise ValueError("Mapping file requires Domain;Service columns.")
            for row in reader:
                d=row["Domain"].strip().lower()
                if VALID_DOMAIN.fullmatch(d) and row["Service"].strip():
                    labels[d]=row["Service"].strip()
    return labels

# Fixed data schema. Preferred order is configured in config_finder.py.
FINDER_FIELDS = [
    "Domain Group / Sender Domain","Service (Suggested)","Original Sender Domains","Score","Evidence Strength",
    "Messages","First Contact","Last Contact","First Registration Evidence (Subject)",
    "Last Closure Evidence (Subject)","Status Hint","Evidence Categories","Languages (Matched Patterns)",
    "Source File No.","Account Confirmed","Decision","Notes",
]

_USE_CONFIG = object()

def csv_rows(results, minimum, labels, column_order=None, output_columns=_USE_CONFIG, exclude_columns=_USE_CONFIG):
    """Yield sorted CSV rows in the configured column order."""
    columns = select_columns(
        FINDER_FIELDS, FINDER_COLUMN_ORDER if column_order is None else column_order,
        FINDER_OUTPUT_COLUMNS if output_columns is _USE_CONFIG else output_columns,
        FINDER_EXCLUDE_COLUMNS if exclude_columns is _USE_CONFIG else exclude_columns,
        strict=True,
    )
    yield columns
    for domain,row in sorted(results.items(),key=lambda x:(-score(x[1]),-x[1]["n"],x[0])):
        s=score(row)
        if s<minimum:
            continue
        strength="Strong" if s>=75 else "Moderate" if s>=40 else "Weak" if s else "No evidence"
        values = {
            "Domain Group / Sender Domain": domain,
            "Service (Suggested)": labels.get(domain,labels.get(domain_group(domain),"")),
            "Original Sender Domains": " | ".join(sorted(row["domains"])),
            "Score": s,
            "Evidence Strength": strength,
            "Messages": row["n"],
            "First Contact": row["first"],
            "Last Contact": row["last"],
            "First Registration Evidence (Subject)": row["registration"],
            "Last Closure Evidence (Subject)": row["closure"],
            "Status Hint": status(row),
            "Evidence Categories": " | ".join(f"{n}: {c}" for n,c in row["kat"].most_common()),
            "Languages (Matched Patterns)": " | ".join(sorted(row["langs"])),
            "Source File No.": " | ".join(sorted(row["sources"],key=int)),
            "Account Confirmed": "", "Decision": "", "Notes": "",
        }
        yield [values[h] for h in columns]

def write_csv(path, rows):
    """Write a new UTF-8 CSV with formula-prefix protection."""
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f,delimiter=";")
        for row in rows:
            w.writerow(["'"+v if isinstance(v,str) and (v.lstrip().startswith(("=","+","-","@")) or v.startswith(("\t","\r","\n"))) else v for v in row])

def selftest():
    """Test recognition, deduplication, privacy and column order."""
    import tempfile
    import mailbox
    from email.message import EmailMessage
    examples = {
        "DE":"Dein Konto wurde erstellt","EN":"Your account has been created",
        "FR":"Votre compte a été créé","ES":"Tu cuenta ha sido creada",
        "IT":"Il tuo account è stato creato","PT":"A sua conta foi criada",
        "NL":"Je account is aangemaakt","PL":"Twoje konto zostało utworzone",
        "TR":"Hesabınız oluşturuldu","SV":"Ditt konto har skapats","JA":"アカウントが作成されました"}
    for lang,subject in examples.items():
        ev,ls,hits=detect(subject,"")
        assert "Registration completed" in hits and lang in ls,(lang,ev,ls)
    # At least one typical phrase per category and language.
    for lang,categories in SEARCH_PATTERNS.items():
        for cat,phrases in categories.items():
            if not phrases:
                continue
            example=phrases[0]
            ev,ls,hits=detect(example,"")
            assert cat in hits,(lang,cat,example,ev)
    assert detect("Newsletter","Your account has been created")[0]["Registration completed"]<=20
    assert domain_group("mail.example.com")=="example.com"
    assert domain_group("news.example.co.uk")=="example.co.uk"
    assert domain_group("mail.tenant.github.io")=="mail.tenant.github.io"
    assert domain_group("other.example.com")=="other.example.com"
    assert detect("Guest checkout order confirmation","")[0]["Order/invoice"]<=10
    assert "Account closure reported" not in detect("Account deletion requested","")[0]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        files=[p/"INBOX",p/"All Mail"]
        data=[
            ("accounts@example.com","Your account has been created","1","",False),
            ("security.example@example.com","New login","2","",False),
            ("robot@mail.example.com","Reset your password","3","",False),
            ("robot@mail.example.com","Your account has been deleted","4","",False),
            ("robot@guest.example","Guest checkout order confirmation","5","",False),
            ("robot@news.example","Newsletter","6","Verify your email",True),
            ("robot@foreign.example","アカウントが作成されました","7","",False),
            ("robot@request.example","Account deletion requested","8","",False),
        ]
        for n,file in enumerate(files):
            b=mailbox.mbox(file)
            for sender,subject,mid,body,marketing in (data if n==0 else data[:2]):
                m=EmailMessage()
                m["From"]=sender; m["Subject"]=subject; m["Message-ID"]=f"<{mid}@test.example>"
                m["Date"]="Wed, "+("25" if mid=="4" else "18")+" Dec 2024 12:00:00 +0000"
                if marketing: m["List-Unsubscribe"]="<mailto:unsubscribe@example.com>"
                m.set_content(body)
                b.add(m)
            b.close()
        mapping = p/"services.csv"
        mapping.write_text("Domain;Service\nexample.com;Example Service\n", encoding="utf-8")
        assert read_labels(mapping)["example.com"] == "Example Service"
        originals=[f.read_bytes() for f in files]
        groups,raw,stats=analyze(files)
        assert stats["duplicates"]==2 and stats["analysed"]==8 and not stats["read_errors"],stats
        assert groups["example.com"]["n"]==4 and score(groups["example.com"])==95
        assert status(groups["example.com"]).startswith("Account closure reported")
        assert groups["example.com"]["kat"]["Password reset"]==1
        assert score(groups["news.example"])<25
        assert score(groups["guest.example"])<25
        assert status(groups["request.example"]).startswith("Deletion request")
        assert [f.read_bytes() for f in files]==originals
        write_csv(p/"test.csv",csv_rows(groups,25,LABELS,output_columns=None,exclude_columns=[]))
        rows=list(csv.DictReader((p/"test.csv").open(encoding="utf-8-sig"),delimiter=";"))
        assert len(rows)==3,rows
        assert rows[0]["Original Sender Domains"]=="example.com | mail.example.com"
        # Change the order without losing values or columns.
        custom = list(csv_rows(groups,25,LABELS,["Score","Notes"],output_columns=None,exclude_columns=[]))
        assert custom[0][:2]==["Score","Notes"]
        assert set(custom[0])==set(FINDER_FIELDS)
        assert dict(zip(custom[0],custom[1]))["Original Sender Domains"]==rows[0]["Original Sender Domains"]
        assert str(dict(zip(custom[0],custom[1]))["Score"])==rows[0]["Score"]
        selected = list(csv_rows(groups,25,LABELS,output_columns=["Score","Service (Suggested)"],exclude_columns=[]))
        assert selected[0]==["Score","Service (Suggested)"] and selected[1][0]==95
        excluded = list(csv_rows(groups,25,LABELS,output_columns=None,exclude_columns=["Notes","Score"]))
        assert set(excluded[0]) == set(FINDER_FIELDS)-{"Notes","Score"}
        # A written CSV contains only the selected columns.
        write_csv(p/"selected.csv",iter(selected))
        with (p/"selected.csv").open(encoding="utf-8-sig",newline="") as f:
            assert next(csv.reader(f,delimiter=";"))==selected[0]
        for invalid_selection in ([],["Unknown column"],["Score","Score"]):
            try:
                list(csv_rows(groups,25,LABELS,output_columns=invalid_selection,exclude_columns=[]))
                raise AssertionError("Invalid column selection accepted")
            except ValueError:
                pass
        for invalid in (["Score","Score"],["Unknown column"]):
            try:
                list(csv_rows(groups,25,LABELS,invalid,output_columns=None,exclude_columns=[]))
                raise AssertionError("Invalid column order accepted")
            except ValueError:
                pass
    print("Self-test passed: 11 languages, grouping, deduplication, status, marketing, guest orders, CSV and unchanged source files.")

def main(argv=None):
    """Parse command-line arguments and run the local finder."""
    parser=argparse.ArgumentParser(description=__doc__.split("MIT License:")[0],formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("mbox",nargs="*",type=Path,help="One or more MBOX files or directories (searched recursively)")
    parser.add_argument("--output",type=Path,default=FINDER_OUTPUT_DIRECTORY,help=f"New output directory (default: {FINDER_OUTPUT_DIRECTORY})")
    parser.add_argument("--mapping",type=Path,help="Optional local service mapping CSV (Domain;Service)")
    parser.add_argument("--selftest",action="store_true",help="Run tests using synthetic email only")
    args=parser.parse_args(argv)
    if args.selftest:
        selftest()
        return 0
    if not args.mbox:
        parser.error("Provide at least one MBOX file or directory.")
    return run_finder(args.mbox, args.output, args.mapping)

def run_finder(paths, output=FINDER_OUTPUT_DIRECTORY, mapping=None, *, require_domain=False):
    """Discover and analyse local MBOX files, then write the three exports."""
    paths = [p.expanduser() for p in paths]
    dest = output.expanduser()
    os.umask(0o077)
    try:
        if dest.exists() or dest.is_symlink():
            raise ValueError("Output directory already exists. Choose a new name.")
        columns = select_columns(FINDER_FIELDS,FINDER_COLUMN_ORDER,FINDER_OUTPUT_COLUMNS,FINDER_EXCLUDE_COLUMNS,strict=True)
        if not {"Domain Group / Sender Domain","Original Sender Domains"}.intersection(columns):
            if require_domain:
                raise ValueError("The full workflow needs a domain column in FINDER_OUTPUT_COLUMNS. Check config_finder.py.")
            print("Warning: without a domain column, this CSV cannot be enriched with JDM later.",file=sys.stderr)
        elif "Original Sender Domains" not in columns:
            print("Note: without original sender domains, later JDM matching may be less precise.",file=sys.stderr)
        labels=read_labels(mapping.expanduser() if mapping else None)
        paths=discover_mbox_files(paths)
        print(f"Found {len(paths)} nonempty MBOX file(s) to analyse:", flush=True)
        for index, path in enumerate(paths, 1):
            print(f"  {index}: {str(path)!r}", flush=True)
        groups,raw,stats=analyze(paths)
        dest.mkdir(parents=True,exist_ok=False)
        write_csv(dest/FINDER_EXPORT_NAMES[0],csv_rows(groups,25,labels))
        write_csv(dest/FINDER_EXPORT_NAMES[1],csv_rows(raw,0,labels))
        write_csv(dest/FINDER_EXPORT_NAMES[2],csv_rows(groups,0,labels))
    except (OSError,ValueError) as e:
        print(f"Error: {e}",file=sys.stderr)
        return 1
    print(f"\nAccountSweeper {VERSION} — local statistics:")
    for k in ("read","analysed","duplicates","locally_deleted","missing_domain","read_errors","clipped_messages"):
        print(f"  {k}: {stats[k]}")
    print(f"  Sender domains: {len(raw)}")
    print(f"  Domain groups: {len(groups)}")
    print(f"  Candidate groups: {sum(score(r)>=25 for r in groups.values())}")
    print(f"  CSV directory: {dest}")
    print("Note: heuristic results do not confirm accounts, languages or current status.")
    return 0
if __name__=="__main__":
    sys.exit(main())
