# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Account Finder contributors
"""Editable settings for local JustDeleteMe enrichment."""
from pathlib import Path

JDM_OUTPUT_DIRECTORY = Path("results_jdm")
JDM_DATABASE_PATH = Path("data/justdeleteme.json")

# ----- 1. JustDeleteMe: automatic one-time download -----
# Only if the local database is missing. Existing files are never replaced.
# False or the --offline CLI option prevents network access.
JDM_PREFERRED_LANGUAGE = "en"  # Default instructions/URLs; set e.g. "de" for localised JDM content.
JDM_AUTO_DOWNLOAD = True
JDM_DATABASE_URL = "https://raw.githubusercontent.com/jdm-contrib/jdm/master/_data/sites.json"
JDM_DOWNLOAD_TIMEOUT_SECONDS = 30
JDM_DOWNLOAD_LIMIT_BYTES = 64 * 1024 * 1024


# ----- 2. CSV column order and selection -----
# JDM: [] preserves input column order and appends JDM columns.
# Example: put these columns first; all others are retained:
# JDM_COLUMN_ORDER = ["JDM Service (Suggested)", "Domain Group / Sender Domain",
#                     "Score", "JDM Deletion URL", "Decision"]
# Unavailable names are ignored because the input export may omit optional columns.
JDM_COLUMN_ORDER = []


# None = retain all input columns and append JDM fields in the configured order.
# A list = export exactly the listed columns, in that order.
# JDM_OUTPUT_COLUMNS = ["Domain Group / Sender Domain", "JDM Deletion URL", "Notes"]
JDM_OUTPUT_COLUMNS = None

# Exclusions apply even to an explicit selection.
JDM_EXCLUDE_COLUMNS = []

# ----- 3. Domain matching -----
EMAIL_PATTERN = "^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@[A-Za-z0-9.-]+$"
DOMAIN_SPLIT_PATTERN = r"\s*[|;,]\s*"
# JDM enrichment treats shared domains conservatively.
JDM_SHARED_DOMAINS = {
    "gmail.com", "googlemail.com", "outlook.com", "hotmail.com", "live.com",
    "yahoo.com", "yahoo.de", "icloud.com", "me.com", "gmx.de", "gmx.net",
    "gmx.com", "web.de", "proton.me", "protonmail.com", "t-online.de",
    "aol.com", "sendgrid.net", "mailchimp.com", "mailgun.org", "mailgun.net",
    "amazonses.com", "onmicrosoft.com", "github.io", "wordpress.com",
    "blogspot.com", "myshopify.com", "wixsite.com", "cloudfront.net",
}
PUBLIC_SUFFIXES = {"co.uk", "org.uk", "ac.uk", "gov.uk", "com.au",
                   "net.au", "org.au", "co.nz", "co.jp", "com.br",
                   "com.mx", "co.in", "com.tr", "com.sg", "com.hk",
                   "co.za", "com.pl"}
DIFFICULTY = {
    "easy": "Easy", "medium": "Medium",
    "hard": "Hard", "limited": "Limited",
    "impossible": "Practically impossible (per JDM)",
}
