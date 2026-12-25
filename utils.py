# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Account Finder contributors
"""Shared domain validation and CSV column selection helpers."""

DOMAIN_PATTERN = '(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$'


def ordered_columns(available, preferred, strict=False):
    """Reorder available columns without removing columns or data."""
    available = list(available)
    if not isinstance(preferred, (list, tuple)) or any(not isinstance(x, str) or not x for x in preferred):
        raise ValueError("Column order must be a list of non-empty column names.")
    if len(set(preferred)) != len(preferred):
        raise ValueError("Duplicate column names in the configured order.")
    if len(set(available)) != len(available):
        raise ValueError("Duplicate column names in the CSV schema.")
    unknown = [x for x in preferred if x not in available]
    if strict and unknown:
        raise ValueError("Unknown columns in the configuration: " + ", ".join(unknown))
    front = [x for x in preferred if x in available]
    return front + [x for x in available if x not in front]


def select_columns(available, preferred, include=None, exclude=(), strict=False):
    """Select and order output columns without modifying omitted data."""
    available = list(available)
    if include is None:
        columns = ordered_columns(available, preferred, strict=strict)
    else:
        # Explicit selection is always strict so typos are not hidden.
        ordered_columns(available, include, strict=True)
        columns = list(include)
    ordered_columns(available, exclude, strict=strict)
    columns = [h for h in columns if h not in exclude]
    if not columns:
        raise ValueError("No CSV columns selected. Keep at least one column.")
    return columns
