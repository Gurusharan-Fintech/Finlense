"""Quiz sampling, scoring, and plain-language summaries for FinLens concepts."""

from __future__ import annotations

import hashlib
import random
from typing import Any

from core import terms as _terms

get_term = _terms.get_term


def _quiz_bank(category: str | None = None, difficulty: str | None = None) -> list[dict]:
    """Flatten quiz questions from load_terms() without depending on newer helpers."""
    out: list[dict] = []
    for term in _terms.load_terms():
        if category and term.get("category") != category:
            continue
        if difficulty and term.get("difficulty") != difficulty:
            continue
        row = _clean_question_bank(term)
        out.extend(row)
    return out


def _clean_question_bank(term: dict) -> list[dict]:
    rows: list[dict] = []
    for item in term.get("quiz") or []:
        clean = _clean(item, term)
        if clean is not None:
            clean["difficulty"] = _text(term.get("difficulty"))
            rows.append(clean)
    return rows

REQUIRED_KEYS = (
    "term_id", "term", "category", "question", "options", "answer", "explanation"
)


def _text(value: Any, default: str = "") -> str:
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def _clean(item: dict, term: dict | None = None) -> dict | None:
    """Turn a raw quiz question into the normalized question dict."""
    if not isinstance(item, dict):
        return None
    question = _text(item.get("question"))
    options = item.get("options")
    answer = item.get("answer")
    if not question or not isinstance(options, list) or len(options) != 4:
        return None
    if not isinstance(answer, int) or isinstance(answer, bool) or not (0 <= answer < 4):
        return None
    source = term or {}
    return {
        "term_id": _text(source.get("id")),
        "term": _text(source.get("term")),
        "category": _text(source.get("category")),
        "question": question,
        "options": [str(opt) for opt in options],
        "answer": answer,
        "explanation": _text(item.get("explanation")),
    }


def _term_questions(term: dict) -> list[dict]:
    quiz = term.get("quiz")
    if not isinstance(quiz, list):
        return []
    out = []
    for item in quiz:
        cleaned = _clean(item, term)
        if cleaned is not None:
            out.append(cleaned)
    return out


def _session_seed() -> str:
    """Return a stable per-session salt when running inside Streamlit."""
    try:
        import streamlit as st

        return _text(st.session_state.get("quiz_seed"), "base")
    except Exception:
        return "base"


def _sample_across_terms(rows: list[dict], limit: int, seed_text: str) -> list[dict]:
    """Shuffle per term, then take one question per term in rotating order."""
    if limit <= 0 or not rows:
        return []
    seed = hashlib.sha256(seed_text.encode("utf-8")).digest()
    rng = random.Random(int.from_bytes(seed[:8], "big"))
    buckets: dict[str, list[dict]] = {}
    for row in rows:
        buckets.setdefault(row["term_id"], []).append(dict(row))
    term_ids = list(buckets)
    rng.shuffle(term_ids)
    for bucket in buckets.values():
        rng.shuffle(bucket)

    picked: list[dict] = []
    while len(picked) < limit and term_ids:
        remaining = []
        for tid in term_ids:
            bucket = buckets[tid]
            if not bucket:
                continue
            picked.append(bucket.pop(0))
            if len(picked) >= limit:
                break
            if bucket:
                remaining.append(tid)
        term_ids = remaining
    return picked


def available_question_count(mode: str, scope: str = "") -> int:
    """Return how many valid quiz questions match a mode and scope."""
    mode = _text(mode).lower()
    if mode == "term":
        term = get_term(scope)
        return len(_term_questions(term)) if term else 0
    if mode == "category":
        return len(_quiz_bank(category=scope))
    if mode == "mixed":
        return len(_quiz_bank())
    return 0


def start_quiz(mode: str, scope: str = "", limit: int = 5) -> list[dict]:
    """Build a quiz question list for term, category, or mixed mode."""
    mode = _text(mode).lower()
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 5
    limit = max(1, limit)
    salt = _session_seed()

    if mode == "term":
        term = get_term(scope)
        if not term:
            return []
        return _term_questions(term)

    if mode == "category":
        rows = _quiz_bank(category=scope)
        seed_text = f"category|{scope}|{salt}"
    elif mode == "mixed":
        rows = _quiz_bank()
        seed_text = f"mixed|{salt}"
    else:
        return []

    return _sample_across_terms(rows, limit, seed_text)


def score_answer(question: dict, selected: int) -> tuple[bool, str]:
    """Return (is_correct, explanation) for a selected option index."""
    question = question if isinstance(question, dict) else {}
    answer = question.get("answer")
    valid = (
        isinstance(selected, int)
        and not isinstance(selected, bool)
        and isinstance(answer, int)
        and not isinstance(answer, bool)
        and 0 <= selected < 4
        and selected == answer
    )
    explanation = _text(question.get("explanation"))
    if not explanation:
        options = question.get("options")
        correct_option = ""
        if isinstance(options, list) and 0 <= answer < len(options):
            correct_option = _text(options[answer])
        explanation = (
            f"Correct answer: {correct_option}." if correct_option
            else "Review the term explanation for the right answer."
        )
    return bool(valid), explanation


def quiz_summary(results: list[dict]) -> dict:
    """Summarize a list of answer results into a plain-language score card."""
    items = [r for r in (results or []) if isinstance(r, dict)]
    total = len(items)
    correct = sum(
        1 for r in items
        if r.get("correct") is True or r.get("is_correct") is True
    )
    pct = round((correct / total) * 100) if total else 0
    if not total:
        message = "No questions were answered yet. Start a quiz to check what you know."
    elif pct == 100:
        message = f"You got all {total} right. You have these concepts down."
    elif pct >= 80:
        message = f"You got {correct} of {total} right. You know the main idea; check the one you missed."
    elif pct >= 50:
        message = f"You got {correct} of {total} right. The basics are there; read the explanations for the rest."
    else:
        message = f"You got {correct} of {total} right. Re-read the explanation and give it another go."
    return {"correct": correct, "total": total, "pct": pct, "message": message}
