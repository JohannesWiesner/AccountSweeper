# AccountSweeper

Find forgotten online accounts in your email archives and make closing them easier, without uploading your mailbox.

AccountSweeper is a free, open-source Python tool for reducing your digital footprint. It identifies account-related emails and adds deletion links and instructions from [JustDeleteMe](https://justdeleteme.xyz/).

## Features

- Scan local MBOX files from Thunderbird, Gmail Takeout and other MBOX exports.
- Recognise account-related messages in 11 languages.
- Prioritise potential accounts and deduplicate overlapping archives.
- Add deletion links, difficulty ratings and instructions from JustDeleteMe.
- Export customisable CSV files for review in Excel or LibreOffice Calc.
- Run locally on Linux or Windows with no third-party Python packages.

## Installation

You need Python 3.11 or newer and a local MBOX archive.

```bash
git clone https://github.com/JohannesWiesner/AccountSweeper.git
cd AccountSweeper
```

For Gmail, export your mail with Google Takeout, or fully synchronise Thunderbird and close it before reading its local mailbox files. Use the actual MBOX file, not the Thunderbird profile directory. Thunderbird mailbox files may have no extension.

## Quick start

Run both account discovery and deletion-information lookup in one command:

```bash
python3 accountsweeper.py --all "/path/to/INBOX"
```

On Windows, use `py -3` instead of `python3` if needed.

Open `results/account_candidates_jdm.csv` (UTF-8, semicolon-delimited) in your spreadsheet application to review the suggested services, evidence, and deletion instructions. Verify each account and link before acting.

The default output directory contains:

| File | Contents |
| --- | --- |
| `account_candidates_jdm.csv` | Prioritised candidates with deletion information |
| `account_candidates.csv` | Prioritised candidates before enrichment |
| `all_sender_domains.csv` | All original sender domains |
| `all_domain_groups.csv` | All inferred domain groups |

## Usage

| Mode | Purpose |
| --- | --- |
| `--all` | Find accounts and enrich prioritised candidates (default workflow) |
| `--find` | Find accounts only |
| `--enrich` | Add deletion information to existing CSV files |

Enrich all three finder exports, rather than candidates only:

```bash
python3 accountsweeper.py --all "/path/to/INBOX" --all-files --output results_full
```

Run the stages independently, including processing multiple MBOX files:

```bash
python3 accountsweeper.py --find INBOX Archive --output results_scan
python3 accountsweeper.py --enrich results_scan/account_candidates.csv --output results_jdm
```

JustDeleteMe's public database is downloaded automatically if missing. To work offline, provide an existing local JSON file:

```bash
python3 accountsweeper.py --all INBOX --offline --database data/justdeleteme.json --output results_offline
```

Use `--enrich --refresh` on an existing enriched CSV to update its generated JDM fields while retaining manual notes and decisions. Choose a new output directory; existing output files are never silently overwritten. If enrichment fails during `--all`, the finder CSVs remain available for retry with `--enrich`.

Use `python3 accountsweeper.py --help` for all options. The individual `find_accounts.py` and `enrich_with_jdm.py` scripts remain independently executable.

## Configuration

Edit these files to customise the two stages:

| File | Settings |
| --- | --- |
| `config_finder.py` | Multilingual patterns, scoring, grouping, CSV columns |
| `config_jdm.py` | Database path, automatic download, language, matching, CSV columns |

For example, set `FINDER_OUTPUT_COLUMNS` or `JDM_OUTPUT_COLUMNS` to a list of the exact columns you want, in your preferred order. Set the corresponding `*_EXCLUDE_COLUMNS` to hide specific columns. Keep either `Domain Group / Sender Domain` or `Original Sender Domains` in finder exports for the JDM step.

## Privacy and limitations

- Email scanning and domain matching run locally; only the optional public JustDeleteMe dataset is downloaded. No mailbox, personal address or sender domain is sent to a third party by the tool.
- Source archives and CSVs remain unchanged. Keep your account lists private and out of public repositories.
- Scores are heuristic: candidates may not be real or active accounts, and accounts without surviving emails may be missed.
- AccountSweeper does not log in, send deletion requests, or delete accounts automatically. Verify the provider and deletion URL, save important data and check subscriptions or dependent logins before closing an account.

## Contributing and license

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Run tests using synthetic data with `python3 -m unittest discover -s tests -v`.

AccountSweeper is released under the [MIT License](LICENSE). The independently maintained [JustDeleteMe dataset](https://github.com/jdm-contrib/jdm) is also MIT-licensed and is downloaded separately, not bundled. AccountSweeper is not affiliated with JustDeleteMe, Thunderbird or Google.
