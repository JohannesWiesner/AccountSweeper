"""Public regression tests; never process a real mailbox or access the network."""
import csv
import json
import mailbox
import os
import subprocess
import tempfile
import sys
import unittest
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]


class SmokeTests(unittest.TestCase):
    """Run self-contained suites and exercise the unified CLI offline."""

    def run_script(self, script, *args, expected=0):
        """Invoke a script from the repository root and capture its output."""
        process = subprocess.run(
            [sys.executable, str(ROOT / script), *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
        return process.stdout + process.stderr

    def test_account_discovery(self):
        """Exercise synthetic MBOX parsing, scoring, grouping and CSV selection."""
        self.run_script("find_accounts.py", "--selftest")

    def test_justdeleteme(self):
        """Exercise synthetic JDM matching, CSV preservation and mocked downloads."""
        self.run_script("enrich_with_jdm.py", "--selftest")

    def test_cli_options(self):
        """Check the current command-line options in CLI help."""
        finder = self.run_script("find_accounts.py", "--help")
        self.assertIn("--output", finder)
        self.assertIn("--mapping", finder)
        jdm = self.run_script("enrich_with_jdm.py", "--help")
        for option in ("--database", "--output", "--refresh", "--offline"):
            self.assertIn(option, jdm)


    def test_unified_cli_options(self):
        """Show usage and reject conflicting or misplaced options."""
        help_text = self.run_script("accountsweeper.py")
        for option in ("--find", "--enrich", "--all", "--all-files", "--database", "--offline"):
            self.assertIn(option, help_text)
        for args in (
            ("--find", "--enrich", "input"),
            ("--find", "input", "--all-files"),
            ("--find", "input", "--database", "db.json"),
            ("--find", "input", "--offline"),
            ("--enrich", "input", "--mapping", "map.csv"),
            ("--all", "input", "--refresh"),
            ("--all",),
        ):
            with self.subTest(args=args):
                self.run_script("accountsweeper.py", *args, expected=2)

    def test_unified_workflows(self):
        """Exercise all modes, optional enrichment scope and failure recovery."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = root / "mail.mbox"
            box = mailbox.mbox(archive)
            for sender, subject in (
                ("accounts@example.com", "Your account has been created"),
                ("newsletter@example.net", "Newsletter"),
            ):
                msg = EmailMessage()
                msg["From"] = sender
                msg["Subject"] = subject
                msg["Date"] = "Wed, 18 Dec 2024 12:00:00 +0000"
                msg["Message-ID"] = f"<{sender}>"
                msg.set_content(subject)
                box.add(msg)
            box.close()
            original = archive.read_bytes()
            db = root / "jdm.json"
            db.write_text(json.dumps([
                {"name": "Example", "domains": ["example.com"],
                 "difficulty": "easy", "url": "https://example.com/delete"},
            ]), encoding="utf-8")
            mapping = root / "services.csv"
            mapping.write_text("Domain;Service\nexample.com;My Example\n", encoding="utf-8")

            raw_names = {"account_candidates.csv", "all_sender_domains.csv", "all_domain_groups.csv"}
            default = root / "default"
            self.run_script("accountsweeper.py", "--all", str(archive), "--offline",
                            "--database", str(db), "--output", str(default), "--mapping", str(mapping))
            self.assertEqual({p.name for p in default.iterdir()}, raw_names | {"account_candidates_jdm.csv"})
            result = default / "account_candidates_jdm.csv"
            with result.open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file, delimiter=";"))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["Service (Suggested)"], "My Example")
            self.assertEqual(rows[0]["JDM Deletion URL"], "https://example.com/delete")
            raw_before = (default / "account_candidates.csv").read_bytes()
            result_before = result.read_bytes()

            all_files = root / "all_files"
            self.run_script("accountsweeper.py", "--all", str(archive), "--all-files", "--offline",
                            "--database", str(db), "--output", str(all_files))
            enriched_names = {Path(name).stem + "_jdm.csv" for name in raw_names}
            self.assertEqual({p.name for p in all_files.iterdir()}, raw_names | enriched_names)

            finder = root / "finder"
            self.run_script("accountsweeper.py", "--find", str(archive), "--output", str(finder))
            self.assertEqual({p.name for p in finder.iterdir()}, raw_names)
            enrichment = root / "enrichment"
            self.run_script("accountsweeper.py", "--enrich", str(finder / "account_candidates.csv"),
                            "--offline", "--database", str(db), "--output", str(enrichment))
            self.assertEqual({p.name for p in enrichment.iterdir()}, {"account_candidates_jdm.csv"})

            # A failed enrichment must keep finder exports available for a retry.
            partial = root / "partial"
            error = self.run_script("accountsweeper.py", "--all", str(archive), "--offline",
                                    "--database", str(root / "missing.json"), "--output", str(partial),
                                    expected=1)
            self.assertIn("Finder CSV files remain", error)
            self.assertEqual({p.name for p in partial.iterdir()}, raw_names)

            # Existing outputs are not overwritten.
            self.run_script("accountsweeper.py", "--all", str(archive), "--offline", "--database", str(db),
                            "--output", str(default), expected=1)
            self.assertEqual((default / "account_candidates.csv").read_bytes(), raw_before)
            self.assertEqual(result.read_bytes(), result_before)
            self.assertEqual(archive.read_bytes(), original)


    def test_recursive_mbox_discovery(self):
        """Detect real mailboxes by content, skip metadata, and deduplicate inputs."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            mail = root / "ImapMail"
            account = mail / "imap.example.com"
            nested = account / "[Google Mail].sbd"
            nested.mkdir(parents=True)
            excluded = account / "cache2"
            excluded.mkdir()

            def make_mailbox(path, sender):
                """Write one synthetic registration message to an MBOX file."""
                msg = EmailMessage()
                msg["From"] = sender
                msg["Subject"] = "Your account has been created"
                msg["Date"] = "Wed, 18 Dec 2024 12:00:00 +0000"
                msg["Message-ID"] = f"<{sender}>"
                msg.set_content("Welcome.")
                box = mailbox.mbox(path)
                box.add(msg)
                box.close()

            inbox = account / "INBOX"
            make_mailbox(inbox, "accounts@example.com")
            archive = nested / "Alle Nachrichten"
            archive.write_bytes(inbox.read_bytes())  # Same message, distinct physical mailbox.
            unusual = nested / "archive.custom"
            make_mailbox(unusual, "accounts@example.net")

            # Valid contents with a known excluded name are skipped in directory scans.
            make_mailbox(account / "INBOX.MSF", "accounts@index.example")
            make_mailbox(excluded / "INBOX", "accounts@cache.example")
            (account / "logins.json").write_text('{"fictional":true}', encoding="utf-8")
            (account / "empty.mbox").touch()
            (account / "fake.mbox").write_bytes(b"From hello\nThis is not an email.\n")
            (account / "message.eml").write_text("From: person@example.org\nSubject: Welcome\n\nhello", encoding="utf-8")
            (account / "long.mbox").write_bytes(b"From " + b"x" * 100000)

            outside = root / "outside"
            outside.mkdir()
            external_mail = outside / "external"
            make_mailbox(external_mail, "accounts@outside.example")
            link_path = account / "linked-mail"
            dir_link = account / "linked-dir"
            symlink_created = False
            try:
                link_path.symlink_to(external_mail)
                dir_link.symlink_to(outside, target_is_directory=True)
                symlink_created = True
            except (OSError, NotImplementedError):
                # Creating symlinks requires extra privileges on some Windows hosts.
                pass

            originals = {p: p.read_bytes() for p in (inbox, archive, unusual, external_mail)}
            db = root / "jdm.json"
            db.write_text(json.dumps([{"name": "Example", "domains": ["example.com"],
                                       "difficulty": "easy", "url": "https://example.com/delete"}]),
                          encoding="utf-8")
            result = root / "results"
            output = self.run_script(
                "accountsweeper.py", "--all", str(mail), str(inbox), str(nested),
                "--offline", "--database", str(db), "--output", str(result),
            )
            self.assertIn("Found 3 nonempty MBOX file(s)", output)
            self.assertIn("duplicates: 1", output)
            with (result / "account_candidates_jdm.csv").open(encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file, delimiter=";"))
            self.assertEqual({row["Domain Group / Sender Domain"] for row in rows},
                             {"example.com", "example.net"})
            self.assertEqual({p: p.read_bytes() for p in originals}, originals)
            self.assertEqual({row["JDM Match"] for row in rows}, {"Match", "No match"})

            # Standalone finder can also discover directories.
            standalone = root / "standalone"
            self.run_script("find_accounts.py", str(nested), "--output", str(standalone))
            self.assertTrue((standalone / "account_candidates.csv").is_file())

            # An explicitly supplied valid MBOX is checked by content, even with an excluded suffix.
            direct = root / "direct"
            self.run_script("accountsweeper.py", "--find", str(account / "INBOX.MSF"), "--output", str(direct))
            with (direct / "account_candidates.csv").open(encoding="utf-8-sig", newline="") as file:
                self.assertEqual(next(csv.DictReader(file, delimiter=";"))["Domain Group / Sender Domain"],
                                 "index.example")

            # Explicit invalid inputs and directories without MBOX files must fail cleanly.
            empty_dir = root / "empty"
            empty_dir.mkdir()
            invalid_inputs = [account / "fake.mbox", account / "empty.mbox", empty_dir, root / "missing"]
            if symlink_created:
                invalid_inputs.extend([link_path, dir_link])
            for n, invalid in enumerate(invalid_inputs):
                with self.subTest(path=invalid.name):
                    target = root / f"invalid{n}"
                    self.run_script("accountsweeper.py", "--find", str(invalid), "--output", str(target), expected=1)
                    self.assertFalse(target.exists())


    def test_jdm_download_from_missing_database(self):
        """Exercise the real downloader and enrichment with mocked HTTPS only."""
        import enrich_with_jdm as jdm

        payload = json.dumps([
            {"name": "Example", "domains": ["example.com"],
             "difficulty": "easy", "url": "https://example.com/delete"},
        ]).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "account_candidates.csv"
            source.write_text("Domain Group / Sender Domain;Score\nexample.com;85\n", encoding="utf-8")
            database = root / "data" / "justdeleteme.json"
            output = root / "results"
            original = source.read_bytes()

            # Mock only the HTTP boundary so download_jdm's validation and
            # ensure_database's actual missing-database path both execute.
            with patch.object(jdm, "build_opener") as build_opener:
                response = MagicMock()
                response.geturl.return_value = jdm.JDM_DATABASE_URL
                response.read.return_value = payload
                opener = build_opener.return_value
                opener.open.return_value.__enter__.return_value = response
                self.assertEqual(jdm.run_enrichment([source], output, database), 0)
                response.read.assert_called_once_with(jdm.JDM_DOWNLOAD_LIMIT_BYTES + 1)
                opener.open.assert_called_once()
                self.assertEqual(database.read_bytes(), payload)
                self.assertEqual(source.read_bytes(), original)
                with (output / "account_candidates_jdm.csv").open(encoding="utf-8-sig", newline="") as file:
                    row = next(csv.DictReader(file, delimiter=";"))
                self.assertEqual(row["JDM Deletion URL"], "https://example.com/delete")
                # Subsequent lookups must not download again.
                self.assertEqual(jdm.run_enrichment([source], root / "again", database), 0)
                opener.open.assert_called_once()

    def test_jdm_download_size_limit(self):
        """Validate configured download limits and reject oversized responses."""
        import enrich_with_jdm as jdm

        for invalid in (0, -1, "100", None):
            with self.subTest(limit=invalid), patch.object(jdm, "JDM_DOWNLOAD_LIMIT_BYTES", invalid):
                with patch.object(jdm, "build_opener") as opener:
                    with self.assertRaisesRegex(ValueError, "JDM_DOWNLOAD_LIMIT_BYTES"):
                        jdm.download_jdm()
                    opener.assert_not_called()
        with patch.object(jdm, "JDM_DOWNLOAD_LIMIT_BYTES", 5):
            with patch.object(jdm, "build_opener") as build_opener:
                response = MagicMock()
                response.geturl.return_value = jdm.JDM_DATABASE_URL
                response.read.return_value = b"123456"
                build_opener.return_value.open.return_value.__enter__.return_value = response
                with self.assertRaisesRegex(ValueError, "size limit"):
                    jdm.download_jdm()
                response.read.assert_called_once_with(6)


if __name__ == "__main__":
    unittest.main()
