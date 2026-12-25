#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Account Finder contributors
"""Account Cleanup 0.5.0 — enrich local CSV files with JustDeleteMe.
Compatible with the previous Account Finder 0.1–0.4 CSV schemas.

Examples:
  python3 enrich_with_jdm.py results/account_candidates.csv
  python3 enrich_with_jdm.py results/*.csv --database data/justdeleteme.json --output results_jdm
  python3 enrich_with_jdm.py results_jdm/account_candidates_jdm.csv --refresh --output results_jdm_updated
  python3 enrich_with_jdm.py --selftest

Python standard library only. No account deletion or email transmission.
When the local JDM file is missing, the public JSON file can be downloaded
(only if configured). --offline disables the download.
Source: https://github.com/jdm-contrib/jdm (MIT License).
No JDM dataset is bundled in this repository.

MIT License
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener
from urllib.error import URLError

from legacy_schema import migrate_header, migrate_value, LEGACY_FILE_STEMS

from config import (
    DOMAIN_PATTERN, EMAIL_PATTERN, DOMAIN_SPLIT_PATTERN, DIFFICULTY,
    JDM_SHARED_DOMAINS as SHARED, PUBLIC_SUFFIXES, JDM_COLUMN_ORDER, ordered_columns,
    JDM_OUTPUT_COLUMNS, JDM_EXCLUDE_COLUMNS, select_columns,
    JDM_PREFERRED_LANGUAGE, JDM_AUTO_DOWNLOAD, JDM_DATABASE_URL, JDM_DOWNLOAD_TIMEOUT_SECONDS, JDM_DOWNLOAD_LIMIT_BYTES,
)

VERSION = "0.5.0"
DOMAIN_RE = re.compile(DOMAIN_PATTERN)
EMAIL_RE = re.compile(EMAIL_PATTERN)
JDM_FIELDS = [
    "JDM Match", "JDM Service (Suggested)", "JDM Candidates",
    "JDM Match Type", "JDM Matched Domains", "JDM Unmatched Domains",
    "JDM Deletion Difficulty", "JDM Deletion URL", "JDM Deletion Instructions",
    "JDM Instruction Language", "JDM Contact Email", "JDM Note",
    "JDM Local File Date", "JDM Snapshot ID",
]
MANUAL_FIELDS = ["Deletion Requested On", "Deletion Confirmed On"]
DOMAIN_HEADERS = ("Domain Group / Sender Domain", "Sender Domain", "Domain", "Domain Group")
ORIGINAL_HEADER = "Original Sender Domains"
# Senders on shared email/delivery domains do not establish an account
# at the mail provider. Do not suggest a deletion URL for these domains.
# Common multi-part public suffixes; not a full public suffix list.

def domain(value):
    """Normalise only valid domains, never arbitrary text or email addresses."""
    if not isinstance(value, str):
        return ""
    value = value.strip().rstrip(".").lower()
    try:
        value = value.encode("idna").decode("ascii")
    except UnicodeError:
        return ""
    if not DOMAIN_RE.fullmatch(value) or value in PUBLIC_SUFFIXES:
        return ""
    if value.rsplit(".", 1)[-1].isdigit():
        return ""
    return value

def shared(d):
    """Recognise shared email, delivery and hosting domains."""
    return any(d == suffix or d.endswith("."+suffix) for suffix in SHARED)

def build_index(raw):
    """Validate JSON and index valid service domains."""
    try:
        items = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError):
        raise ValueError("JDM file is not valid UTF-8 JSON.")
    if not isinstance(items, list):
        raise ValueError("JDM JSON must contain a list of service objects.")
    index = defaultdict(set)
    records = {}
    skipped = 0
    for i, entry in enumerate(items):
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str) or not entry["name"].strip():
            skipped += 1
            continue
        ds = entry.get("domains")
        if not isinstance(ds, list):
            skipped += 1
            continue
        valid = {d for d in (domain(x) for x in ds) if d}
        if not valid:
            skipped += 1
            continue
        records[i] = entry
        for d in valid:
            index[d].add(i)
    if not index:
        raise ValueError("No valid service domains found in the JDM file.")
    return index, records, skipped

def dataset(path):
    """Load a local JDM file with its snapshot identifier, read-only."""
    raw = path.read_bytes()
    index, records, skipped = build_index(raw)
    digest = hashlib.sha256(raw).hexdigest()
    date = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).date().isoformat()
    return index, records, skipped, digest, date

def is_official_url(url):
    """Allow only HTTPS files from the official JDM repository."""
    u = urlsplit(url)
    return (u.scheme == "https" and u.hostname == "raw.githubusercontent.com"
            and u.port in (None, 443) and not u.username and not u.password
            and u.path.startswith("/jdm-contrib/jdm/")
            and u.path.endswith("/_data/sites.json") and not u.query and not u.fragment)

class OfficialRedirect(HTTPRedirectHandler):
    """Prevent redirects outside the official JDM repository."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        """Reject unexpected redirect targets before a follow-up request."""
        if not is_official_url(newurl):
            raise ValueError("Unexpected redirect target during JDM download.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def download_jdm():
    """Download only public JDM JSON, without transmitting local CSV data."""
    if not is_official_url(JDM_DATABASE_URL):
        raise ValueError("JDM_DATABASE_URL must point to the official HTTPS JSON file.")
    if not isinstance(JDM_DOWNLOAD_LIMIT_BYTES, int) or JDM_DOWNLOAD_LIMIT_BYTES <= 0:
        raise ValueError("JDM_DOWNLOAD_LIMIT_BYTES must be positive.")
    request = Request(JDM_DATABASE_URL, headers={
        "User-Agent": "AccountCleanup-JDM/0.5.0", "Accept": "application/json, text/plain",
    })
    opener = build_opener(OfficialRedirect())
    try:
        with opener.open(request, timeout=JDM_DOWNLOAD_TIMEOUT_SECONDS) as response:
            if not is_official_url(response.geturl()):
                raise ValueError("Unexpected download target.")
            raw = response.read(JDM_DOWNLOAD_LIMIT_BYTES + 1)
    except (URLError, TimeoutError) as e:
        raise ValueError("Could not download the JDM database. Check your connection or provide the JSON manually.") from e
    if len(raw) > JDM_DOWNLOAD_LIMIT_BYTES:
        raise ValueError("JDM download exceeds the configured size limit.")
    return raw

def ensure_database(path, offline=False, downloader=None, auto_download=None):
    """Download only a missing file and validate JSON before exclusive creation."""
    if path.exists() or path.is_symlink():
        if not path.is_file():
            raise ValueError("JDM database path is not a regular file.")
        return False
    enabled = JDM_AUTO_DOWNLOAD if auto_download is None else auto_download
    if offline or not enabled:
        raise ValueError("JDM database is missing. Download is disabled; provide a local JSON file.")
    print("JDM database is missing: downloading only the public JSON file ...",flush=True)
    raw = (download_jdm if downloader is None else downloader)()
    build_index(raw)  # Never save HTTP error pages, empty data or invalid data.
    path.parent.mkdir(parents=True,exist_ok=True)
    created = False
    try:
        with path.open("xb") as f:
            created = True
            f.write(raw)
    except FileExistsError:
        # Never overwrite a file created concurrently.
        return False
    except OSError:
        if created:
            path.unlink(missing_ok=True)
        raise
    print("Public JDM database saved locally; subsequent matching is offline.")
    return True

def lookup(d, index):
    # Prefer exact matches, then the longest known parent domain.
    # A dot boundary prevents matching notexample.com to example.com.
    """Look up exact matches and the longest matching parent domain."""
    if shared(d):
        return set(), "", "shared"
    if d in index:
        return index[d], d, "exact"
    labels = d.split(".")
    for start in range(1, len(labels)-1):
        parent = ".".join(labels[start:])
        if parent in PUBLIC_SUFFIXES or shared(parent):
            continue
        if parent in index:
            return index[parent], parent, "parent"
    return set(), "", "none"

def read_text(entry, key):
    """Read a string from a dataset entry, otherwise return an empty value."""
    value = entry.get(key, "")
    return value.strip() if isinstance(value, str) else ""

def safe_url(value):
    """Accept only syntactically plausible HTTP(S) links."""
    try:
        url = urlsplit(value)
        if any(c.isspace() or ord(c)<32 or ord(c)==127 for c in value) or "\\" in value:
            return ""
        if url.scheme.lower() not in ("http", "https") or not url.hostname or url.username or url.password:
            return ""
        if not domain(url.hostname):
            return ""
        # Invalid ports should not accidentally be exported.
        _ = url.port
        return value
    except (ValueError, UnicodeError):
        return ""

def safe_contact(value):
    """Validate the public contact address from the dataset."""
    if not EMAIL_RE.fullmatch(value):
        return ""
    return value if domain(value.rsplit("@", 1)[1]) else ""

def payload(entry, preferred_language=None):
    """Select preferred instructions and URLs, falling back to default JDM data."""
    preferred = JDM_PREFERRED_LANGUAGE if preferred_language is None else preferred_language
    preferred = preferred.strip().lower()
    if not re.fullmatch(r"[a-z]{2,3}(?:-[a-z]{2,8})?", preferred):
        raise ValueError("JDM_PREFERRED_LANGUAGE must be a language code, e.g. en or de.")
    default_url = safe_url(read_text(entry, "url"))
    note = read_text(entry, "notes")
    lang = "Default (typically English)" if note else ""
    if preferred != "en":
        local_url = safe_url(read_text(entry, "url_" + preferred))
        local_note = read_text(entry, "notes_" + preferred)
        if local_note:
            note, lang = local_note, preferred
        url = local_url or default_url
    else:
        url = default_url
    difficulty = DIFFICULTY.get(read_text(entry, "difficulty").lower(), "Unknown")
    contact = safe_contact(read_text(entry, "email"))
    return url, note, lang, difficulty, contact

def signature(entry):
    # Entries with identical names and deletion information are
    # functionally equivalent. Variants with different links or instructions stay separate.
    """Compare service variants using their relevant deletion information."""
    return (read_text(entry, "name").casefold(), payload(entry))

def match_row(row, index, records, digest, date):
    """Enrich an account row with conservative JDM matches."""
    out = dict.fromkeys(JDM_FIELDS, "")
    out["JDM Local File Date"] = date
    out["JDM Snapshot ID"] = digest[:16]
    listed = [domain(x) for x in re.split(DOMAIN_SPLIT_PATTERN, row.get(ORIGINAL_HEADER, ""))]
    originals = sorted(set(d for d in listed if d))
    group = next((domain(row.get(h, "")) for h in DOMAIN_HEADERS if domain(row.get(h, ""))), "")
    ds = originals or ([group] if group else [])
    if not ds:
        out["JDM Match"] = "Invalid/missing domain"
        out["JDM Note"] = "No valid domain in the input row."
        return out
    hits, misses, shared_domains = [], [], []
    ids = set()
    for d in ds:
        found, matched, kind = lookup(d, index)
        if kind == "shared":
            shared_domains.append(d)
        elif found:
            ids.update(found)
            hits.append((d, matched, kind))
        else:
            misses.append(d)
    # Do not guess from the group domain: original domains provide more precise evidence.
    # If applicable, the group domain is matched through parent-domain lookup.
    out["JDM Matched Domains"] = " | ".join(f"{d} → {m}" for d,m,_ in hits)
    out["JDM Unmatched Domains"] = " | ".join(sorted(set(misses + shared_domains)))
    names = sorted({read_text(records[i], "name") for i in ids}, key=str.casefold)
    out["JDM Candidates"] = " | ".join(names)
    notes = []
    if shared_domains:
        notes.append("Shared/mail delivery domain detected; cannot identify a service from it.")
    if misses:
        notes.append("Not all sender domains could be matched.")
    if not ids:
        out["JDM Match"] = "Shared domain — review" if shared_domains else "No match"
        out["JDM Note"] = " ".join(notes) or "Domain not found in the local JDM directory."
        return out
    unique = defaultdict(list)
    for i in ids:
        unique[signature(records[i])].append(i)
    if len(unique) != 1 or shared_domains:
        out["JDM Match"] = "Ambiguous — review"
        out["JDM Match Type"] = "Multiple variants/uncertain match"
        notes.append("No deletion URL selected. Review candidates manually before making a decision.")
        out["JDM Note"] = " ".join(notes)
        return out
    i = min(next(iter(unique.values())))
    entry = records[i]
    url, instruction, lang, difficulty, contact = payload(entry)
    kind = "Exact domain match" if all(k=="exact" for _,_,k in hits) else "Subdomain match"
    out["JDM Match"] = "Partial match — review" if misses else "Match"
    out["JDM Match Type"] = kind
    out["JDM Service (Suggested)"] = read_text(entry, "name")
    out["JDM Deletion Difficulty"] = difficulty
    out["JDM Deletion URL"] = url
    out["JDM Deletion Instructions"] = instruction
    out["JDM Instruction Language"] = lang
    out["JDM Contact Email"] = contact
    if not url:
        notes.append("No valid HTTP(S) deletion URL available.")
    elif urlsplit(url).scheme.lower()=="http":
        notes.append("Link uses unencrypted HTTP; verify before use.")
    notes.append("Account existence is not confirmed; verify deletion information before use.")
    out["JDM Note"] = " ".join(notes)
    return out

def safe_cell(value):
    # Protect only newly imported JDM data. Existing user data
    # is deliberately left unchanged.
    """Neutralise potential formula prefixes in newly imported JDM fields."""
    if value and (value.lstrip().startswith(("=", "+", "-", "@")) or value.startswith(("\t", "\r", "\n"))):
        return "'"+value
    return value

def read_csv(path):
    # Account Cleanup writes UTF-8 with BOM and semicolons. Also accept
    # CSV files saved with commas or tabs by LibreOffice/Excel.
    """Read supported UTF-8 CSV formats and migrate known legacy headers."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        first = f.readline()
        if not first:
            raise ValueError(f"Empty CSV file: {path.name}")
        sep = None
        for delim in (";", ",", "\t"):
            header = next(csv.reader([first], delimiter=delim))
            if any(migrate_header(h) in DOMAIN_HEADERS + (ORIGINAL_HEADER,) for h in header):
                sep = delim
                break
        if sep is None:
            raise ValueError(f"No supported domain column found: {path.name}")
        f.seek(0)
        reader = csv.reader(f, delimiter=sep, strict=True)
        headers = [migrate_header(h) for h in next(reader)]
        if len(set(headers)) != len(headers) or any(not h for h in headers):
            raise ValueError(f"Duplicate or empty CSV header: {path.name}")
        rows = []
        for n, values in enumerate(reader, 2):
            if not values:
                continue
            if len(values) != len(headers):
                raise ValueError(f"Invalid column count in {path.name}, record {n}.")
            rows.append({h:migrate_value(h,v) for h,v in zip(headers,values)})
    return headers, rows, sep

_USE_CONFIG = object()

def prepare(path, index, records, digest, date, refresh=False, column_order=None, output_columns=_USE_CONFIG, exclude_columns=_USE_CONFIG):
    """Enrich and order rows without changing existing manual fields."""
    headers, rows, sep = read_csv(path)
    existing = [h for h in JDM_FIELDS if h in headers]
    if existing and not refresh:
        raise ValueError(f"JDM columns already present: {path.name}. Use --refresh to update JDM data.")
    extra = [h for h in JDM_FIELDS + MANUAL_FIELDS if h not in headers]
    result_headers = select_columns(
        headers + extra, JDM_COLUMN_ORDER if column_order is None else column_order,
        JDM_OUTPUT_COLUMNS if output_columns is _USE_CONFIG else output_columns,
        JDM_EXCLUDE_COLUMNS if exclude_columns is _USE_CONFIG else exclude_columns,
    )
    summary = Counter()
    for row in rows:
        new = match_row(row,index,records,digest,date)
        summary[new["JDM Match"]] += 1
        row.update({k:safe_cell(v) for k,v in new.items()})
        for h in MANUAL_FIELDS:
            row.setdefault(h,"")
    return result_headers, rows, sep, summary

def write_csv(path, headers, rows, sep):
    # Create exclusively; do not overwrite existing files or symbolic links.
    """Write a new CSV using the selected column order."""
    with path.open("x", encoding="utf-8-sig", newline="") as f:
        writer=csv.DictWriter(f, fieldnames=headers, delimiter=sep, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def selftest():
    """Test matching, CSV compatibility, safety and column ordering."""
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as td:
        p = Path(td)
        db = p/"jdm.json"
        sample = [
            {"name":"Example", "domains":["example.com"], "url":"https://example.com/delete",
             "url_de":"https://example.com/de/loeschen","difficulty":"easy",
             "notes":"English","notes_de":"Anleitung; mit Komma, und\nZeilenumbruch"},
            {"name":"Special service", "domains":["account.example.com"],"difficulty":"hard",
             "url":"https://account.example.com/contact","email":"privacy@example.com"},
            {"name":"Regional A","domains":["regional.example"],"difficulty":"easy","url":"https://regional.example/a"},
            {"name":"Regional B","domains":["regional.example"],"difficulty":"limited","url":"https://regional.example/b"},
            {"name":"Delivery service","domains":["gmail.com"],"url":"https://gmail.com/delete","difficulty":"easy"},
            {"name":"Security test","domains":["bad.example"],"url":"javascript:alert(1)","notes":"=1+1","difficulty":"hard"},
            {"name":"Guest","domains":["co.uk"]},
            {"name":"Other","domains":["example.co.uk"]},
            {"name":"International domain","domains":["bücher.example"]},
        ]
        db.write_text(json.dumps(sample,ensure_ascii=False),encoding="utf-8")
        idx,records,skip,digest,date=dataset(db)
        assert skip==1
        def match(d,orig=""):
            """Match a fictional domain against the test dataset."""
            return match_row({"Domain Group / Sender Domain":d,ORIGINAL_HEADER:orig},idx,records,digest,date)
        assert match("example.com")["JDM Service (Suggested)"]=="Example"
        assert match("mail.example.com")["JDM Match Type"]=="Subdomain match"
        assert match("mail.example.com")["JDM Deletion URL"]=="https://example.com/delete"
        assert payload(sample[0],preferred_language="de")[0]=="https://example.com/de/loeschen"
        assert payload(sample[0],preferred_language="de")[2]=="de"
        assert match("account.example.com")["JDM Service (Suggested)"]=="Special service"
        assert match("example.com","mail.example.com | account.example.com")["JDM Match"]=="Ambiguous — review"
        assert not match("regional.example")["JDM Deletion URL"]
        assert match("regional.example")["JDM Match"]=="Ambiguous — review"
        assert match("notexample.com")["JDM Match"]=="No match"
        assert match("mail.notexample.com")["JDM Match"]=="No match"
        assert match("some.co.uk")["JDM Match"]=="No match"
        assert match("gmail.com")["JDM Match"]=="Shared domain — review"
        assert match("example.com","mail.example.com | unknown.example")["JDM Match"]=="Partial match — review"
        assert match("bad.example")["JDM Deletion URL"]==""
        assert match("bücher.example")["JDM Service (Suggested)"]=="International domain"
        assert safe_cell("=1+1")=="'=1+1"
        assert safe_url("https://example.com@evil.example/a")==""
        assert safe_url("https://example.com\\evil.example/a")==""
        assert safe_url("https://example.com:invalid/a")==""
        # Test legacy and current CSV compatibility, original data and manual notes.
        for n,domain_header in enumerate(("Sender Domain","Domain Group / Sender Domain")):
            src=p/f"input{n}.csv"
            sep=";" if n==0 else ","
            heads=[domain_header,"Score","Notes","Decision","Deletion Requested On"]
            data=[["example.com","85","My; note\nsecond line","Keep","2026-01-02"],
                  ["bad.example","25","= Existing entry","Delete",""]]
            with src.open("w",encoding="utf-8-sig",newline="") as f:
                w=csv.writer(f,delimiter=sep); w.writerow(heads); w.writerows(data)
            before=src.read_bytes()
            h,rows,delimiter,stats=prepare(src,idx,records,digest,date,output_columns=None,exclude_columns=[])
            assert h==ordered_columns(heads+JDM_FIELDS+[x for x in MANUAL_FIELDS if x not in heads],JDM_COLUMN_ORDER) and delimiter==sep
            assert rows[0]["Notes"]==data[0][2] and rows[0]["Decision"]=="Keep"
            assert rows[0]["Deletion Requested On"]=="2026-01-02"
            assert rows[1]["JDM Deletion Instructions"]=="'=1+1"
            target=p/f"output{n}.csv"
            write_csv(target,h,rows,sep)
            assert src.read_bytes()==before
            assert stats["Match"]==2
            try:
                write_csv(target,h,rows,sep)
                raise AssertionError("Overwriting was possible")
            except FileExistsError:
                pass
            try:
                prepare(target,idx,records,digest,date)
                raise AssertionError("Existing JDM columns accepted without opt-in")
            except ValueError:
                pass
            hh,rr,_,_=prepare(target,idx,records,digest,date,refresh=True,output_columns=None,exclude_columns=[])
            assert hh==h and rr[0]["Notes"]==data[0][2] and rr[0]["Deletion Requested On"]=="2026-01-02"
            ordered, custom, _, _ = prepare(src,idx,records,digest,date,column_order=["JDM Deletion URL","Notes","Not present"],output_columns=None,exclude_columns=[])
            assert ordered[:2]==["JDM Deletion URL","Notes"]
            assert set(ordered)==set(h)
            assert custom==rows
            selected, subset_rows, _, _ = prepare(src,idx,records,digest,date,output_columns=["JDM Deletion URL","Notes"],exclude_columns=[])
            assert selected==["JDM Deletion URL","Notes"]
            subset_file=p/f"subset{n}.csv"
            write_csv(subset_file,selected,subset_rows,sep)
            with subset_file.open(encoding="utf-8-sig",newline="") as f:
                r=csv.DictReader(f,delimiter=sep)
                assert r.fieldnames==selected and next(r)["Notes"]==data[0][2]
            excluded, _, _, _ = prepare(src,idx,records,digest,date,output_columns=None,exclude_columns=["Score","JDM Note"])
            assert set(excluded)==set(h)-{"Score","JDM Note"}
            assert src.read_bytes()==before
        legacy_file = p/"legacy.csv"
        with legacy_file.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f,delimiter=";")
            w.writerow(["Absenderdomain","Punkte","Hinweisstärke","Hinweiskategorien","Notizen","Entscheidung"])
            w.writerow(["example.com","85","Stark","Registrierung abgeschlossen: 2 | Passwortreset: 1","Meine Notiz","Behalten"])
        legacy_before=legacy_file.read_bytes()
        lh,lr,_,_=prepare(legacy_file,idx,records,digest,date,output_columns=None,exclude_columns=[])
        assert "Sender Domain" in lh and "Notes" in lh and "Absenderdomain" not in lh
        assert lr[0]["Evidence Strength"]=="Strong"
        assert lr[0]["Evidence Categories"]=="Registration completed: 2 | Password reset: 1"
        assert lr[0]["Notes"]=="Meine Notiz" and lr[0]["Decision"]=="Behalten"
        assert legacy_file.read_bytes()==legacy_before
        # Offline download tests: existing, missing and invalid files, and offline mode.
        download_target=p/"missing"/"jdm.json"
        calls=[]
        def fake_download():
            """Simulate the download and count calls."""
            calls.append(1)
            return db.read_bytes()
        assert ensure_database(download_target,downloader=fake_download,auto_download=True)
        assert download_target.read_bytes()==db.read_bytes() and len(calls)==1
        assert not ensure_database(download_target,downloader=fake_download,auto_download=True)
        assert not ensure_database(download_target,offline=True,downloader=fake_download)
        assert len(calls)==1
        for kwargs in ({"offline":True,"auto_download":True},{"auto_download":False}):
            try:
                ensure_database(p/"offline.json",downloader=fake_download,**kwargs)
                raise AssertionError("Download occurred despite being disabled")
            except ValueError:
                pass
        assert len(calls)==1
        assert not (p/"offline.json").exists()
        try:
            ensure_database(p/"invalid.json",downloader=lambda:b"<html>Error</html>",auto_download=True)
            raise AssertionError("Invalid JSON file was saved")
        except ValueError:
            pass
        assert not (p/"invalid.json").exists()
        assert is_official_url(JDM_DATABASE_URL)
        assert not is_official_url("https://evil.example/jdm-contrib/jdm/master/_data/sites.json")
        assert not is_official_url("http://raw.githubusercontent.com/jdm-contrib/jdm/master/_data/sites.json")
        print("Self-test passed: CSV compatibility, exact/parent domains, IDN, ambiguity,")
        print("shared domains, missing matches, safe URLs, instructions, formula protection,")
        print("column selection, refresh, original values, mocked download and overwrite protection.")

def main():
    """Parse CLI options and write only new CSV files."""
    parser=argparse.ArgumentParser(description=__doc__.split("MIT License")[0],formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("csv",nargs="*",type=Path,help="One or more Account Cleanup / Account Finder CSV exports")
    parser.add_argument("--database","--datenbank",dest="database",type=Path,default=Path("data/justdeleteme.json"),help="Local JDM JSON file (default: data/justdeleteme.json)")
    parser.add_argument("--output","--ausgabe",dest="output",type=Path,default=Path("results_jdm"),help="Directory for new CSV exports (default: results_jdm)")
    parser.add_argument("--refresh","--aktualisieren",dest="refresh",action="store_true",help="Recompute only existing generated JDM columns")
    parser.add_argument("--offline",action="store_true",help="No network download; a local JDM JSON file is required")
    parser.add_argument("--selftest",action="store_true",help="Run tests using synthetic data and mocked downloads")
    args=parser.parse_args()
    if args.selftest:
        selftest()
        return 0
    if not args.csv:
        parser.error("Provide at least one CSV file or use --selftest.")
    os.umask(0o077)
    try:
        if any(not src.expanduser().is_file() for src in args.csv):
            raise ValueError("At least one input CSV file is missing.")
        db=args.database.expanduser()
        downloaded = ensure_database(db,offline=args.offline)
        idx,records,skipped,digest,date=dataset(db)
        dest=args.output.expanduser()
        if dest.exists() and not dest.is_dir():
            raise ValueError("Output must be a directory.")
        prepared=[]
        targets=set()
        # Validate all inputs before writing outputs.
        for src in args.csv:
            src=src.expanduser()
            stem=src.stem[:-4] if src.stem.endswith("_jdm") else src.stem
            stem=LEGACY_FILE_STEMS.get(stem,stem)
            target=dest/(stem+"_jdm.csv")
            if target.resolve() in targets or target.exists() or target.is_symlink():
                raise ValueError(f"Output file already exists or is duplicated: {target.name}. Choose a different --output directory.")
            targets.add(target.resolve())
            h,rows,sep,summary=prepare(src,idx,records,digest,date,args.refresh)
            prepared.append((target,h,rows,sep,summary))
        dest.mkdir(parents=True,exist_ok=True)
        print(f"JustDeleteMe enrichment {VERSION}: local database, {len(records)} indexable entries, {len(idx)} domains.")
        print(f"Non-indexable entries: {skipped}")
        print(f"Local file date (mtime): {date}; SHA-256: {digest}")
        for target,h,rows,sep,summary in prepared:
            write_csv(target,h,rows,sep)
            print(f"\n{target.name}: {len(rows)} rows")
            for k,v in sorted(summary.items()):
                print(f"  {k}: {v}")
        print(f"\nNew CSV files in: {dest}")
        for target, hds, _, _, _ in prepared:
            if not any(h in hds for h in DOMAIN_HEADERS+(ORIGINAL_HEADER,)):
                print(f"Note: {target.name} cannot be enriched again without a domain column.")
        print("Original files unchanged. No accounts deleted. Matching was local.")
        print("Public dataset downloaded." if downloaded else "Existing local database used; no network access.")
    except (OSError,ValueError,csv.Error) as e:
        print(f"Error: {e}",file=sys.stderr)
        return 1
    return 0

if __name__=="__main__":
    sys.exit(main())
