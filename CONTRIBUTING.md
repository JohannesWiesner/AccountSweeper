# Contributing to AccountSweeper

Thank you for helping people discover and close forgotten accounts.

## Use synthetic data only

Never include your actual mailbox archive, account CSV, personal email addresses,
credentials, browser exports or unredacted screenshots in a commit, pull request
or issue. Reproduce problems with fictional domains such as `example.com`,
synthetic MBOX messages or a minimal synthetic JustDeleteMe JSON record.

## Development

- Use Python 3.11 or newer. The runtime has no third-party dependencies.
- Keep local scanning and reference-data downloads separate.
- Use the current CSV schema and preserve manually edited columns.
- Add short docstrings to new functions and document any configuration changes.
- New languages and phrases belong in `SEARCH_PATTERNS` in `config_finder.py`. Use existing
  category names or update the classifier and tests when changing the schema.
- Avoid new network calls involving email-derived data or automatic account deletion.
- The root `.gitignore` is an explicit allowlist. Add only intended source files
  to that list if introducing new modules or tests. Never force-add personal data.

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

The standalone `--selftest` commands also run their corresponding suites in `tests/`.

Before committing, review `git status --short` and `git diff --cached --stat`.
For a security-related issue, follow [SECURITY.md](SECURITY.md).

Contributions are licensed under the same MIT License as this project.
