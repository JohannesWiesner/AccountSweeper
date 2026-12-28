# AccountSweeper

![AccountSweeper — find forgotten accounts and review deletion options](assets/logo.png)

Find forgotten online accounts in your email archives and make closing them easier, without uploading your mailbox.

AccountSweeper is a free, open-source Python tool for reducing your digital footprint. It identifies account-related emails and adds deletion links and instructions from [JustDeleteMe](https://justdeleteme.xyz/).

## Features

- Scan local MBOX files or automatically discover them in directories, including Thunderbird and other mail exports.
- Recognise account-related messages in 11 languages.
- Prioritise potential accounts and deduplicate overlapping archives.
- Add deletion links, difficulty ratings and instructions from JustDeleteMe.
- Export customisable CSV files for review in Excel or LibreOffice Calc.
- Run locally on Linux or Windows with no third-party Python packages.

## Installation

You need Python 3.11 or newer and local email archives in MBOX format.

```bash
git clone https://github.com/JohannesWiesner/AccountSweeper.git
cd AccountSweeper
```

AccountSweeper reads local email archives in MBOX format, independent of the email provider. Use archives exported by your provider (e.g. Google Takeout) or mailbox files stored by Thunderbird. When using Thunderbird, fully synchronise your emails and close it before scanning. Mailbox files do not need a `.mbox` extension.

For Gmail, prefer the fully synchronised **All Mail** mailbox (called *Alle Nachrichten* in German) when available. It includes received, sent and archived mail, excluding Spam and Trash, and avoids scanning overlapping labels.

## Quick start

Run both account discovery and deletion-information lookup in one command:

```bash
python3 accountsweeper.py --all "/path/to/INBOX"
```

Or point AccountSweeper at a mailbox directory, such as Thunderbird's `ImapMail` directory:

```bash
python3 accountsweeper.py --all "/path/to/ImapMail/"
```

One or more files, directories, or a mixture of both can be supplied. Directories are searched recursively; nonempty MBOX files are recognised by their content, not their extension. Index files and configured non-mail files are ignored, and symbolic links are not followed during discovery. The selected mailboxes are listed before scanning. Explicitly supplied unrecognised or empty files produce an error.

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
| `config_finder.py` | Mailbox discovery exclusions, multilingual patterns, scoring, grouping, CSV columns |
| `config_jdm.py` | Database path, automatic download, language, matching, CSV columns |

To customise recursive discovery, edit `MBOX_EXCLUDE_FILE_PATTERNS` or `MBOX_EXCLUDE_DIRECTORY_PATTERNS` (case-insensitive filename/directory glob patterns). These apply to directory searches; explicitly supplied regular files are still checked by content.

For example, set `FINDER_OUTPUT_COLUMNS` or `JDM_OUTPUT_COLUMNS` to a list of the exact columns you want, in your preferred order. Set the corresponding `*_EXCLUDE_COLUMNS` to hide specific columns. Keep either `Domain Group / Sender Domain` or `Original Sender Domains` in finder exports for the JDM step.

## Privacy and limitations

- Email scanning and domain matching run locally; only the optional public JustDeleteMe dataset is downloaded. No mailbox, personal address or sender domain is sent to a third party by the tool.
- Source archives and CSVs remain unchanged. Keep your account lists private and out of public repositories.
- MBOX detection checks a bounded first-message header; malformed archives may be missed. Unreadable paths discovered in directories produce warnings.
- Scores are heuristic: candidates may not be real or active accounts, and accounts without surviving emails may be missed.
- AccountSweeper does not log in, send deletion requests, or delete accounts automatically. Verify the provider and deletion URL, save important data and check subscriptions or dependent logins before closing an account.

## Contributing and license

Contributions are welcome; see [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md). Run tests using synthetic data with `python3 -m unittest discover -s tests -v`.

AccountSweeper is released under the [MIT License](LICENSE). The independently maintained [JustDeleteMe dataset](https://github.com/jdm-contrib/jdm) is also MIT-licensed and is downloaded separately, not bundled. AccountSweeper is not affiliated with JustDeleteMe, Thunderbird or Google.
