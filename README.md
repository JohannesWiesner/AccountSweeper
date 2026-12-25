# Account Cleanup

**Find forgotten online accounts and make deleting them easier — without handing your mailbox to a third party.**

Account Cleanup is a privacy-first, multilingual tool that analyses local email archives, identifies potential online accounts, and enriches the results with account deletion information from [JustDeleteMe](https://justdeleteme.xyz/).

It is intended for people who want to reduce their digital footprint, close unused accounts, and keep a manageable inventory of their remaining online services.

> Account Cleanup is an account **discovery and deletion-assistance** tool. It does not log in to services, send deletion requests, automatically delete accounts, or prove that an account still exists.

## Features

- Local analysis of one or more MBOX archives, including Thunderbird and Google Takeout exports.
- Rule-based recognition of registration, verification, login, password reset, subscription, order and account-closure messages.
- Search patterns for **11 languages**: English, German, French, Spanish, Italian, Portuguese, Dutch, Polish, Turkish, Swedish and Japanese.
- Deduplication across overlapping archives, conservative subdomain grouping, and prioritised account candidates.
- Configurable search patterns, scoring, domain grouping, output columns and column order in a single Python configuration file.
- Optional offline JustDeleteMe lookup for service names, deletion URLs, difficulty ratings and instructions.
- UTF-8 CSV exports compatible with spreadsheet software.
- Python standard library only; no external runtime dependencies or API keys.

## How it works

```mermaid
flowchart TD
    A["Local MBOX archives"] --> B["find_accounts.py"]
    B --> C["Candidate CSV and complete domain inventory"]
    C --> D["enrich_with_jdm.py"]
    E["Local JustDeleteMe JSON"] --> D
    D --> F["Enriched CSV with deletion information"]
    F --> G["Review, keep or delete accounts manually"]
```

The two steps are independent. Refreshing deletion information does not require scanning email archives again.

## Quick start

### Requirements

- Python 3.11 or newer is recommended.
- A local MBOX archive (or an existing Account Finder CSV for the enrichment step).
- No Python package installation is required.

The tools were developed for local use on Linux and Windows. On Windows, use `py -3` instead of `python3` if needed.

Clone or download this repository, then run all commands from its root directory. For example, after replacing `YOUR_GITHUB_USERNAME` with the repository owner's username:

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/account-cleanup.git
cd account-cleanup
```

### 1. Find candidate accounts

For Gmail, use Google Takeout to export Mail as MBOX, or fully synchronise the relevant folders in Thunderbird and close Thunderbird before reading its local mailbox files. Thunderbird MBOX files may not have a filename extension. The analyser expects MBOX files, not a Thunderbird profile directory or a Maildir archive.

```bash
python3 find_accounts.py "/path/to/All Mail" --output results
```

Multiple files are supported:

```bash
python3 find_accounts.py "/path/to/INBOX" "/path/to/Archive" --output results
```

On Windows, the same command with a Windows path works:

```powershell
py -3 find_accounts.py "C:\Users\YourName\MailExport\mail.mbox" --output results
```

With the default configuration, the output directory contains:

| File | Contents |
| --- | --- |
| `account_candidates.csv` | Prioritised domain groups with account-related evidence |
| `all_sender_domains.csv` | All recognised original sender domains |
| `all_domain_groups.csv` | All inferred domain groups |

A domain group is only a potential service, not a confirmed account.

### 2. Add account deletion information

```bash
python3 enrich_with_jdm.py results/account_candidates.csv --output results_jdm
```

The output is `results_jdm/account_candidates_jdm.csv`. You can enrich multiple CSVs together on shells that expand wildcards:

```bash
python3 enrich_with_jdm.py results/*.csv --output results_jdm
```

Alternatively, explicitly list each input CSV (works on Windows as well).

The default database location is `data/justdeleteme.json`. If it is missing, the enrichment script retrieves the public dataset from the official [JustDeleteMe repository](https://github.com/jdm-contrib/jdm) over HTTPS. The JSON is checked before it is saved. An existing database is never replaced automatically. No mailbox, personal address, sender domain or CSV row is sent to JustDeleteMe or GitHub during this lookup.

For completely offline use, provide the JSON file yourself and disable downloading:

```bash
python3 enrich_with_jdm.py results/account_candidates.csv \
  --database data/justdeleteme.json --offline --output results_jdm_offline
```

You can also permanently disable downloads in `config.py`:

```python
JDM_AUTO_DOWNLOAD = False
```

The enrichment script uses English/default JDM instructions and URLs. To prefer localised upstream content, set `JDM_PREFERRED_LANGUAGE = "de"` (or another supported language code) in `config.py`. Instructions and service names are taken from the upstream dataset, not machine-translated. Ambiguous matches are flagged for human review rather than automatically picking a deletion link. Missing matches remain in the output.

### 3. Review the results

Open the CSV in LibreOffice Calc, Excel, or another spreadsheet application. The default encoding is UTF-8 with a BOM; the finder uses a semicolon delimiter. The enrichment tool also accepts comma- or tab-delimited UTF-8 input and preserves the detected delimiter.

CSV filenames, column names, generated status values, and terminal messages are in English. The following table explains the most important fields:

| CSV column | Meaning |
| --- | --- |
| `Domain Group / Sender Domain` | Inferred domain group or original sender domain |
| `Service (Suggested)` | Suggested service name |
| `Original Sender Domains` | Original sender domains retained as evidence |
| `Score` | Heuristic priority score (not a probability) |
| `Evidence Strength` | Evidence strength |
| `Messages` | Number of distinct analysed messages |
| `First Contact` / `Last Contact` | Earliest / latest observed message date |
| `Status Hint` | Inferred status, not proof of an open account |
| `Evidence Categories` | Evidence categories and counts |
| `Account Confirmed` | Manual account confirmation |
| `Decision` / `Notes` | Manual decision / notes |
| `JDM Service (Suggested)` | Service name suggested by JustDeleteMe |
| `JDM Match Type` | Type of domain match |
| `JDM Deletion Difficulty` | Deletion difficulty as recorded by JDM |
| `JDM Deletion URL` / `JDM Deletion Instructions` | Deletion link / instructions |
| `Deletion Requested On` / `Deletion Confirmed On` | Manual tracking of deletion requests and confirmations |

Never follow a deletion link without checking the provider and destination first. Save important data, cancel applicable subscriptions and check dependent logins before closing a verified account.

## Configuration

Both scripts import `config.py`. Open the file to change recognition phrases, scoring, sender-domain grouping and output configuration. Evidence category names are in English; keep them unchanged unless you also adapt the classifier and its tests. Recognition phrases remain multilingual.

### Search patterns

`SEARCH_PATTERNS` maps each language to named evidence categories and a list of literal phrases. You can append a phrase without editing the analysis code:

```python
SEARCH_PATTERNS["EN"]["Registration completed"].append(
    "your profile has been successfully created"
)
```

Text is normalised for case, punctuation and diacritics. Phrases are not regular expressions. Additional languages may contain only a subset of the existing categories. Use `UNSEGMENTED_LANGUAGES` for languages without normal word spaces.

### Choose columns and their order

```python
# Use None to retain all columns, then apply the order and exclude lists.
FINDER_OUTPUT_COLUMNS = None
FINDER_COLUMN_ORDER = ["Service (Suggested)", "Score", "Evidence Strength"]
FINDER_EXCLUDE_COLUMNS = ["Source File No."]

# Or export only the listed columns, in precisely this order.
JDM_OUTPUT_COLUMNS = [
    "Domain Group / Sender Domain",
    "Original Sender Domains",
    "JDM Service (Suggested)",
    "Score",
    "JDM Deletion Difficulty",
    "JDM Deletion URL",
    "Decision",
    "Notes",
]
JDM_EXCLUDE_COLUMNS = []
```

An explicit `*_OUTPUT_COLUMNS` list takes precedence over `*_COLUMN_ORDER`; the exclusion list is applied afterwards. Unknown names in an explicit selection and duplicate names are rejected. Unavailable names in the JDM order/exclusion lists are ignored to support older schemas.

An excluded column is omitted from the new output, not deleted from the source file. Retain at least one domain column for future JDM enrichment. Keeping the original sender domains improves matching quality. Keep manually edited decision and note columns if you want to carry them into subsequent exports.

### Optional service name mapping

A local UTF-8 semicolon-delimited file can contain additional domain-to-service mappings:

```csv
Domain;Service
example.com;Example Service
```

```bash
python3 find_accounts.py "/path/to/INBOX" --mapping data/services.csv --output results_custom
```

### Update existing enrichment results

Once you have a newer local database, or have changed the output configuration, generate a fresh copy without rescanning email:

```bash
python3 enrich_with_jdm.py results_jdm/account_candidates_jdm.csv \
  --refresh --output results_jdm_updated
```

Only generated JDM fields are recomputed. Other existing columns, including manual decisions and notes, are preserved unless you explicitly omit them via the export configuration. Previous files are not overwritten.

### Migrating from versions 0.1–0.4

The enrichment script automatically converts known German CSV headers and generated finder values to English. It preserves manual decisions, notes, custom fields and original input files. Previously enriched CSVs require `--refresh` to regenerate the JDM fields. A fresh export uses the English filenames for standard legacy input files.

If you customised column lists, scoring or search categories in an older `config.py`, use the English names in the new configuration and reapply your changes. The original German CLI flags remain valid: `--ausgabe`, `--zuordnung`, `--datenbank`, and `--aktualisieren`.

## Privacy and safety

- MBOX files and source CSV files are opened read-only. The email analyser never connects to a mailbox server.
- Email parsing uses sender domains, message metadata, subjects and a limited amount of message text. Attachments are not analysed as evidence. Full subjects, message bodies, authentication codes and personal mailbox addresses are not exported by the analyser.
- Account candidate lists themselves can contain sensitive service domains. Keep them private and do not upload them to a public repository or issue tracker.
- The optional JDM network request downloads only public reference data; the matching takes place locally. `--offline` or `JDM_AUTO_DOWNLOAD = False` prevents that download.
- Output files are created separately and existing files are not silently replaced.
- Newly generated CSV cells are protected against common formula-injection prefixes. Existing user-supplied CSV values are intentionally preserved; review untrusted input before opening it in a spreadsheet.
- The repository's conservative `.gitignore` uses an explicit public source-file allowlist. Mail archives, private CSVs, results, datasets and credentials are ignored by default. It is not a security boundary: manual force-adds and changes to tracked source files can still expose private information. Keep private data outside the repository when possible and inspect staged changes.

## Limitations

This is a work in progress, not an authoritative account database.

- Recognition is phrase-based and can miss unusual, image-only, unsupported-language or deleted emails.
- The reader analyses only a bounded prefix of each message (default 384 KiB raw input and 8,000 characters of text). It is designed for standard MBOX archives and does not guarantee parsing of every malformed message.
- Registration and password-reset emails are evidence, not proof that a sign-up was completed or that an account remains open. Scores are heuristic and not probabilities.
- Not every sender domain represents the actual service. Conservative grouping and JDM lookups can miss or occasionally misidentify providers. JDM coverage and deletion instructions can change.
- Accounts with no surviving email cannot be found by this method. Browser-password inventories, OAuth connections and payment history may provide additional evidence.
- There is no automatic account deletion, credential extraction, cloud AI, graphical interface or browser-logins importer in the current release.

## Tests

All built-in tests use synthetic mail, CSV and JDM data. Download tests mock the response; they do not require a live GitHub request.

```bash
python3 find_accounts.py --selftest
python3 enrich_with_jdm.py --selftest
python3 -m unittest discover -s tests -v
```

A GitHub Actions workflow runs the test suite on Linux and Windows using several Python versions.

## Contributing

Contributions to recognition phrases, parsing, compatibility and documentation are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md). Please use fictional test data only. See [SECURITY.md](SECURITY.md) for private vulnerability reporting.

## License and acknowledgements

Account Cleanup is released under the [MIT License](LICENSE).

The optional public deletion reference data is maintained by [JustDeleteMe and its contributors](https://github.com/jdm-contrib/jdm), a separate MIT-licensed project. Its dataset is downloaded separately and is not included in this repository. Retain its license and attribution if you redistribute its data. Account Cleanup is not affiliated with JustDeleteMe, Thunderbird, or Google.
