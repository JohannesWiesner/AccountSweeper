#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Command-line entry point for AccountSweeper.

Discover accounts in email archives, enrich existing CSV files, or run both
steps in a single local workflow.
"""
import argparse
import sys
from pathlib import Path


def main(argv=None, *, mode=None):
    """Parse options once; the standalone scripts select a fixed workflow."""
    parser = argparse.ArgumentParser(
        description="Find forgotten online accounts and add account deletion information.",
        allow_abbrev=mode is not None,
        epilog="Examples: accountsweeper.py --all INBOX; accountsweeper.py --find INBOX; "
               "accountsweeper.py --enrich results/account_candidates.csv",
    )
    if mode is None:
        modes = parser.add_mutually_exclusive_group(required=True)
        modes.add_argument("--find", action="store_true", help="Analyse local MBOX files or recursively search directories.")
        modes.add_argument("--enrich", action="store_true", help="Enrich one or more existing CSV files with JustDeleteMe.")
        modes.add_argument("--all", action="store_true", help="Find MBOX files, analyse them and enrich the account candidates.")
    else:
        parser.set_defaults(find=mode == "find", enrich=mode == "enrich", all=False)
        parser.add_argument("--selftest", action="store_true", help="Run offline synthetic regression tests.")
    parser.add_argument("inputs", nargs="+" if mode is None else "*", type=Path,
                        help="MBOX files or directories for --find/--all, CSV files for --enrich.")
    parser.add_argument("--output", type=Path, help="Output directory (default: results for --find/--all; results_jdm for --enrich).")
    parser.set_defaults(mapping=None, database=None, offline=False, refresh=False, all_files=False)
    if mode != "enrich":
        parser.add_argument("--mapping", type=Path, help="Optional service mapping CSV (Domain;Service).")
    if mode != "find":
        parser.add_argument("--database", type=Path, help="Local JDM JSON file (default: data/justdeleteme.json).")
        parser.add_argument("--offline", action="store_true", help="Disable JDM downloads; requires an existing database.")
        parser.add_argument("--refresh", action="store_true", help="Recompute existing JDM fields in --enrich mode.")
    if mode is None:
        parser.add_argument("--all-files", action="store_true", help="With --all, enrich all three finder exports instead of candidates only.")

    argv = sys.argv[1:] if argv is None else argv
    if mode is None and not argv:
        parser.print_help()
        return 0
    args = parser.parse_args(argv)
    if getattr(args, "selftest", False):
        # Keep the existing CLI without embedding synthetic fixtures in runtime modules.
        import unittest

        pattern = "test_finder.py" if mode == "find" else "test_jdm.py"
        tests = unittest.defaultTestLoader.discover(str(Path(__file__).parent / "tests"), pattern=pattern)
        return 0 if unittest.TextTestRunner(verbosity=2).run(tests).wasSuccessful() else 1
    if not args.inputs:
        parser.error("Provide at least one input file or directory.")

    if args.mapping is not None and args.enrich:
        parser.error("--mapping requires --find or --all.")
    if (args.database is not None or args.offline) and args.find:
        parser.error("--database and --offline require --enrich or --all.")
    if args.refresh and not args.enrich:
        parser.error("--refresh requires --enrich.")
    if args.all_files and not args.all:
        parser.error("--all-files requires --all.")

    if args.find or args.all:
        from find_accounts import FINDER_EXPORT_NAMES, FINDER_OUTPUT_DIRECTORY, run_finder

        output = (args.output or FINDER_OUTPUT_DIRECTORY).expanduser()
        status = run_finder(args.inputs, output, args.mapping, require_domain=args.all)
        if status != 0 or args.find:
            return status

        # Use the exact filenames produced by the finder, not a directory glob.
        names = FINDER_EXPORT_NAMES if args.all_files else FINDER_EXPORT_NAMES[:1]
        sources = [output / name for name in names]
    else:
        sources = args.inputs

    from enrich_with_jdm import JDM_DATABASE_PATH, JDM_OUTPUT_DIRECTORY, run_enrichment

    if args.enrich:
        output = args.output or JDM_OUTPUT_DIRECTORY

    status = run_enrichment(
        sources, output, args.database or JDM_DATABASE_PATH,
        offline=args.offline, refresh=args.refresh,
    )
    if status != 0 and args.all:
        print(f"Account discovery completed. Finder CSV files remain in {output}; "
              "you can retry with --enrich.", file=sys.stderr)
    return status


if __name__ == "__main__":
    sys.exit(main())
