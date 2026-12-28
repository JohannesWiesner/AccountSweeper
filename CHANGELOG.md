# Changelog

## Unreleased

- Add the AccountSweeper logo to the README.
- Use one argument parser for all three command-line entry points; retain the standalone commands and their offline self-tests.
- Move synthetic fixtures and assertions into the unittest suite and add coverage for malformed CSV rows, equivalent JDM variants and formula protection.
- Avoid allocating unused aggregation records for every message and remove unused per-category maximum scores.
- Share domain validation, CSV writing and formula-prefix protection between discovery and enrichment, while keeping their distinct domain matching policies.
- Simplify JDM variant matching and use the standard CSV dictionary reader with strict validation.

- Fix a type-check regression that prevented automatic JustDeleteMe downloads when the local database was missing. Test the actual downloader with mocked HTTPS.

- Automatically discover nonempty local MBOX files recursively from supplied directories, including extensionless mailboxes, and allow mixed file/directory inputs.
- Add configurable discovery exclusions, bounded content-based detection, duplicate-file prevention and a pre-scan mailbox list.
- Update the README with provider-independent mailbox guidance and the Gmail All Mail recommendation.

- Add a unified `accountsweeper.py` entry point with `--find`, `--enrich` and `--all`; optionally enrich all finder exports.
- Split the configuration into `config_finder.py` and `config_jdm.py`, with shared helpers in `utils.py`.
- Simplify the README around the typical user workflow.

- Remove legacy CSV migration and German CLI and service-mapping aliases.
- Use the current AccountSweeper domain columns for JustDeleteMe enrichment.
- Align documentation and console branding with the AccountSweeper repository.

## 0.5.0

- English comments, docstrings, CLI messages, evidence categories, generated status values, CSV headers and standard output filenames.
- All multilingual recognition phrases retained unchanged.
- Legacy German CSV migration during JDM enrichment, preserving manual values.
- English/default JustDeleteMe instructions, with configurable language preference.

## 0.4.0

- Initial repository-ready release under the name Account Cleanup.
- Local MBOX account discovery, multilingual search patterns and deduplication.
- Separate local JustDeleteMe CSV enrichment with optional missing-database download.
- Configurable CSV column order, selection and exclusion.
- Explicit offline mode, conservative domain matching and no automatic account deletion.
- English documentation and CLI option aliases; previous German CLI flags and CSV schema retained.
- Synthetic self-tests, GitHub Actions workflow, MIT license and a privacy-focused source allowlist.
