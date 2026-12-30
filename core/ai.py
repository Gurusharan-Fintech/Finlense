"""Gemini REST wrapper for plain-English company copy.

No keys, prompts, or responses are logged. Any failure returns "" or {} so
callers fall back to the rule-based copy in core.metrics.
"""

from __future__ import annotations

import json
import re

import requests
import streamlit as st

from core.config import get_gemini_api_key

_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-flash-latest:generateContent"
)
_TIMEOUT_SECONDS = 25
_DECK_KEYS = ("overview", "snapshot", "financials", "valuation", "risks", "takeaway")


def _extract_text(payload) -> str:
    try:
        if not isinstance(payload, dict):
            return ""
        candidates = payload.get("candidates") or []
        if not isinstance(candidates, list) or not candidates:
            return ""
        first = candidates[0] if isinstance(candidates[0], dict) else {}
        content = first.get("content") or {}
        parts = content.get("parts") or []
        if not isinstance(parts, list):
            return ""
        texts = [
            str(part.get("text") or "")
            for part in parts
            if isinstance(part, dict) and part.get("text")
        ]
        return "\n".join(texts).strip()
    except Exception:
        return ""


def generate_text(prompt: str, task: str = "general", max_tokens: int = 500) -> str:
    """Send one prompt to Gemini and return the generated text, or "" on failure."""
    api_key = get_gemini_api_key()
    if not api_key:
        return ""
    try:
        try:
            limit = max(1, min(int(max_tokens), 4096))
        except (TypeError, ValueError):
            limit = 500
        config = {"maxOutputTokens": limit, "temperature": 0.4}
        if task == "deck_copy":
            config["responseMimeType"] = "application/json"
        body = {
            "contents": [{"parts": [{"text": str(prompt)}]}],
            "generationConfig": config,
        }
        response = requests.post(
            _ENDPOINT,
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json=body,
            timeout=_TIMEOUT_SECONDS,
        )
        if response.status_code != 200:
            return ""
        return _extract_text(response.json())
    except Exception:
        return ""


def _clean_summary(text: str) -> str:
    clean = str(text or "").strip()
    clean = re.sub(r"^```(?:json|text)?\s*|\s*```$", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"[*`_]", "", clean)
    clean = re.sub(r"\s+", " ", clean).strip()
    return clean


@st.cache_data(ttl=86400)
def company_ai_summary(ticker: str, facts_json: str) -> str:
    """Ask Gemini for 3 plain sentences about a company; "" on any failure."""
    prompt = (
        "You write for FinLens AI, a financial literacy app for Gen Z students. "
        f"Write exactly 3 short plain-English sentences about {ticker} using ONLY these facts: "
        f"{facts_json}. "
        "Explain any finance word in everyday language. No jargon, no hype, no emojis, "
        "no markdown, no bullet points, no investment advice, and no buy, sell, or hold calls. "
        "Do not invent numbers or details. If a fact is missing or N/A, leave it out or say it is not reported."
    )
    return _clean_summary(generate_text(prompt, task="company_summary", max_tokens=300))


def _parse_deck_copy(text: str) -> dict:
    raw = str(text or "").strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
    start = raw.find("{")
    end = raw.rfind("}")
    if start < 0 or end <= start:
        return {}
    try:
        data = json.loads(raw[start : end + 1])
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    result: dict = {}
    for key in _DECK_KEYS:
        value = data.get(key)
        if not isinstance(value, list) or not value:
            return {}
        lines = []
        for item in value[:3]:
            if not isinstance(item, str):
                return {}
            line = re.sub(r"^\s*[-*\u2022]\s*", "", item.strip())
            line = re.sub(r"[*`_]", "", line)
            line = re.sub(r"\s+", " ", line).strip()[:220]
            if line:
                lines.append(line)
        if not lines:
            return {}
        result[key] = lines
    return result


@st.cache_data(ttl=86400)
def deck_company_copy(ticker: str, facts_json: str) -> dict:
    """Ask Gemini for strict JSON slide copy; {} on any failure."""
    prompt = (
        "You write slide copy for FinLens AI, a plain-English financial literacy app for Gen Z students. "
        f"Using ONLY these facts about {ticker}, return STRICT JSON with no markdown and no extra text. "
        "The JSON must have exactly these six keys: overview, snapshot, financials, valuation, risks, takeaway. "
        "Each key maps to a list of 2 to 3 short plain-English strings of at most 20 words each. "
        "Explain any finance term in everyday language. No hype, no emojis, no investment advice, "
        "no buy, sell, or hold calls, and no invented numbers. "
        "If a fact is missing or N/A, say it is not reported instead of guessing. "
        f"Facts: {facts_json}"
    )
    return _parse_deck_copy(generate_text(prompt, task="deck_copy", max_tokens=900))
