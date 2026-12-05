"""Form parsing helpers shared by the pantry and chore forms."""

from __future__ import annotations

import datetime as dt
from typing import Optional


def parse_required_text(
    raw: str, field: str, errors: dict, *, min_length: int = 1, max_length: int = 120
) -> str:
    value = (raw or "").strip()
    if len(value) < min_length:
        errors[field] = "This field is required." if min_length == 1 else (
            f"Please use at least {min_length} characters."
        )
    elif len(value) > max_length:
        errors[field] = f"Please keep this under {max_length} characters."
    return value


def parse_whole_number(
    raw: str,
    field: str,
    errors: dict,
    *,
    minimum: int = 0,
    label: str = "value",
) -> Optional[int]:
    text = (raw or "").strip()
    if text == "":
        errors[field] = f"Enter a whole number for the {label}."
        return None
    try:
        value = int(text)
    except ValueError:
        errors[field] = f"The {label} must be a whole number."
        return None
    if value < minimum:
        errors[field] = f"The {label} must be {minimum} or more."
        return None
    if value > 1_000_000:
        errors[field] = f"The {label} looks too large."
        return None
    return value


def parse_optional_date(
    raw: str, field: str, errors: dict
) -> Optional[dt.date]:
    text = (raw or "").strip()
    if not text:
        return None
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        errors[field] = "Use a date in the YYYY-MM-DD format, or leave it blank."
        return None


def parse_email(raw: str, field: str, errors: dict) -> str:
    value = (raw or "").strip().lower()
    if not value:
        errors[field] = "Enter your email address."
        return value
    if len(value) > 254 or "@" not in value:
        errors[field] = "Enter a valid email address."
        return value
    local, _, domain = value.partition("@")
    if not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
        errors[field] = "Enter a valid email address."
    return value
