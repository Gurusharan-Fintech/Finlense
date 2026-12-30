"""Terms library loaders, filters, and deterministic daily pick."""

from __future__ import annotations

import hashlib
import json
from datetime import date
from typing import Callable, TypeVar

from core.config import DATA_DIR

F = TypeVar("F", bound=Callable)

CATEGORIES: list[str] = [
    "Investment Banking",
    "Private Equity",
    "Quant",
    "Accounting",
    "Corporate Finance",
    "Markets & Trading",
    "Economics",
    "Personal Finance",
    "Fintech",
]

DIFFICULTIES: list[str] = ["Easy", "Intermediate", "Advanced"]

SUBCATEGORIES: dict[str, list[str]] = {
    "Investment Banking": ["M&A", "ECM", "DCM", "Valuation", "Advisory"],
    "Private Equity": ["Buyouts", "Fund Mechanics", "Returns", "Growth Equity"],
    "Quant": ["Factors & Signals", "Risk Models", "Backtesting", "Strategies", "Simulation"],
    "Accounting": ["Earnings", "Balance Sheet", "Cash Flow"],
    "Corporate Finance": ["Valuation", "Capital Budgeting", "Capital Structure"],
    "Markets & Trading": ["Order Types", "Market Microstructure", "Shorting", "Risk"],
    "Economics": ["Prices", "Monetary Policy", "Business Cycle"],
    "Personal Finance": ["Saving", "Investing", "Budgeting"],
    "Fintech": ["Payments", "Banking APIs", "Wealth Tech"],
}


def _cache_data(func: F) -> F:
    try:
        import streamlit as st

        return st.cache_data(show_spinner=False)(func)
    except Exception:
        return func


@_cache_data
def _load_terms_cached() -> list[dict]:
    path = DATA_DIR / "terms.json"
    try:
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        terms = payload.get("terms") if isinstance(payload, dict) else None
        if not isinstance(terms, list):
            return []
        return [item for item in terms if isinstance(item, dict) and item.get("id")]
    except (OSError, UnicodeError, ValueError, TypeError, AttributeError):
        return []


def load_terms() -> list[dict]:
    """Return all terms from data/terms.json, or [] if missing or malformed."""
    return list(_load_terms_cached())


def search_terms(
    query: str = "",
    category: str | None = None,
    difficulty: str | None = None,
    subcategory: str | None = None,
    limit: int | None = None,
) -> list[dict]:
    """Filter terms by text (term and one-liner) and optional facets."""
    if limit is not None and limit <= 0:
        return []
    needle = (query or "").strip().lower()
    results = []
    for term in load_terms():
        if category and term.get("category") != category:
            continue
        if difficulty and term.get("difficulty") != difficulty:
            continue
        if subcategory and term.get("subcategory") != subcategory:
            continue
        if needle:
            haystack = f"{term.get('term', '')} {term.get('one_liner', '')}".lower()
            if needle not in haystack:
                continue
        results.append(dict(term))
        if limit is not None and len(results) >= limit:
            break
    return results


def get_term(term_id: str) -> dict | None:
    """Look up a single term by id."""
    if not term_id:
        return None
    for term in load_terms():
        if term.get("id") == term_id:
            return dict(term)
    return None


def term_of_the_day() -> dict | None:
    """Return a deterministic term for the current calendar date."""
    terms = load_terms()
    if not terms:
        return None
    seed = hashlib.sha256(date.today().isoformat().encode("utf-8")).digest()
    index = int.from_bytes(seed[:8], "big") % len(terms)
    return dict(terms[index])


def category_counts() -> dict[str, int]:
    """Count terms per declared category, including empty ones."""
    counts = {cat: 0 for cat in CATEGORIES}
    for term in load_terms():
        cat = term.get("category")
        if cat in counts:
            counts[cat] += 1
    return counts


def quiz_bank(category: str | None = None, difficulty: str | None = None) -> list[dict]:
    """Flatten all quiz questions, annotated with term metadata."""
    out: list[dict] = []
    for term in load_terms():
        if category and term.get("category") != category:
            continue
        if difficulty and term.get("difficulty") != difficulty:
            continue
        quiz = term.get("quiz")
        if not isinstance(quiz, list):
            continue
        for item in quiz:
            if not isinstance(item, dict):
                continue
            options = item.get("options")
            answer = item.get("answer")
            question = item.get("question")
            if not isinstance(question, str) or not question.strip():
                continue
            if not isinstance(options, list) or len(options) != 4:
                continue
            if not isinstance(answer, int) or isinstance(answer, bool) or not (0 <= answer < 4):
                continue
            row = dict(item)
            row["term_id"] = term.get("id", "")
            row["term"] = term.get("term", "")
            row["category"] = term.get("category", "")
            row["difficulty"] = term.get("difficulty", "")
            out.append(row)
    return out
