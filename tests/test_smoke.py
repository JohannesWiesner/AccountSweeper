"""Public regression tests; never process a real mailbox or access the network."""
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SmokeTests(unittest.TestCase):
    """Run the two self-contained suites and verify English CLI aliases."""

    def run_script(self, script, *args):
        """Invoke a script from the repository root and capture its output."""
        process = subprocess.run(
            [sys.executable, str(ROOT / script), *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        return process.stdout

    def test_account_discovery(self):
        """Exercise synthetic MBOX parsing, scoring, grouping and CSV selection."""
        self.run_script("find_accounts.py", "--selftest")

    def test_justdeleteme(self):
        """Exercise synthetic JDM matching, CSV preservation and mocked downloads."""
        self.run_script("enrich_with_jdm.py", "--selftest")

    def test_english_cli_aliases(self):
        """Both old and English command-line options appear in CLI help."""
        finder = self.run_script("find_accounts.py", "--help")
        self.assertIn("--output", finder)
        self.assertIn("--ausgabe", finder)
        self.assertIn("--mapping", finder)
        jdm = self.run_script("enrich_with_jdm.py", "--help")
        for option in ("--database", "--output", "--refresh", "--offline", "--datenbank"):
            self.assertIn(option, jdm)


if __name__ == "__main__":
    unittest.main()
