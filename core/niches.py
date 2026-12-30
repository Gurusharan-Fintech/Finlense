"""Video niche templates and the 14-day refresh clock."""

from __future__ import annotations

import json
from datetime import date, datetime
from typing import Callable, TypeVar

from core.config import DATA_DIR

F = TypeVar("F", bound=Callable)
DEFAULT_CADENCE = 14


def _cache_data(func: F) -> F:
    try:
        import streamlit as st

        return st.cache_data(show_spinner=False)(func)
    except Exception:
        return func


@_cache_data
def _load_niches_payload_cached() -> dict:
    path = DATA_DIR / "niches.json"
    try:
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        if isinstance(payload, dict) and isinstance(payload.get("niches"), list):
            return payload
    except (OSError, UnicodeError, ValueError, TypeError, AttributeError):
        pass
    return {}


def load_niches() -> list[dict]:
    """Return all niche templates, or [] if the file is missing or malformed."""
    payload = _load_niches_payload_cached()
    return [dict(item) for item in payload.get("niches", []) if isinstance(item, dict)]


def active_niches() -> list[dict]:
    """Return niches marked active."""
    return [niche for niche in load_niches() if niche.get("active") is True]


def refresh_cadence_days() -> int:
    """Return the configured refresh cadence in days."""
    payload = _load_niches_payload_cached()
    try:
        value = int(payload.get("cadence_days", DEFAULT_CADENCE))
        return value if value > 0 else DEFAULT_CADENCE
    except (TypeError, ValueError):
        return DEFAULT_CADENCE


def _updated_date() -> date | None:
    payload = _load_niches_payload_cached()
    raw = payload.get("updated_at")
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        return datetime.strptime(raw.strip()[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def days_since_refresh() -> int:
    """Days elapsed since the niche set was last updated."""
    updated = _updated_date()
    if updated is None:
        return 0
    return max(0, (date.today() - updated).days)


def days_until_refresh() -> int:
    """Days remaining until the next scheduled niche refresh."""
    return max(0, refresh_cadence_days() - days_since_refresh())
