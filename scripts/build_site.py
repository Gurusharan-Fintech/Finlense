"""Build the public website into _site/ from site/ and data/. Works offline.

Usage: python scripts/build_site.py [--no-decks]
Preview: python -m http.server -d _site
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.concept_ppt import build_concept_deck
from core.metrics import _first_sentence, build_at_a_glance, valuation_note
from core.ppt import build_company_deck
from core.terms import load_terms

TERM_FIELDS = (
    "id", "term", "category", "difficulty", "one_liner", "explanation", "example", "formula",
    "common_mistake", "related", "quiz", "sources",
)

TEXT_FIELDS = ("currency", "sector", "industry", "longBusinessSummary", "website", "country")


def load_companies() -> dict:
    """Largest first. Drops non-numbers Yahoo sometimes sends, such as an "Infinity" P/E."""
    raw = json.loads((ROOT / "data" / "companies.json").read_text(encoding="utf-8"))
    for record in raw.values():
        record["info"] = {
            k: v for k, v in record["info"].items()
            if (k in TEXT_FIELDS if isinstance(v, str) else math.isfinite(v))
        }
    return dict(sorted(raw.items(), key=lambda item: -item[1]["info"].get("marketCap", 0)))


def risk_line(info: dict) -> str:
    """One plain thing that could go wrong, from the most pressing reported number."""
    margin, growth = info.get("profitMargins"), info.get("revenueGrowth")
    debt, pe = info.get("debtToEquity"), info.get("trailingPE")
    if margin is not None and margin < 0:
        return "It spends more than it earns, so it needs savings, loans or new investors."
    if pe is not None and pe > 40:
        return f"At ${pe:,.0f} for each $1 of yearly profit, buyers expect profit to grow a lot. It may not."
    if growth is not None and growth < 0:
        return f"Sales shrank {abs(growth) * 100:.1f}% in the latest quarter compared with a year earlier."
    if debt is not None and debt > 200:
        return f"It owes ${debt / 100:.2f} for every $1 the owners put in, and lenders get paid first."
    if margin is not None and margin < 0.05:
        return f"It keeps only {margin * 100:.1f} cents of each $1 of sales, so small cost rises hurt."
    if pe is not None and 0 < pe < 15:
        return f"At only ${pe:.0f} for each $1 of yearly profit, buyers may expect slower growth or see extra risk."
    if pe is not None and pe > 0:
        return f"If growth slows, ${pe:.0f} for each $1 of yearly profit could look expensive."
    return "Yahoo Finance reports too few figures to name one. Read the latest company filing."


def price_history(record: dict) -> pd.DataFrame:
    return pd.DataFrame(record.get("closes", []), columns=["Date", "Close"])


def glance(record: dict) -> list[dict]:
    """Dashboard cards. A company listed for under a year gets no "1-year change"."""
    history = price_history(record)
    return build_at_a_glance(record["info"], history if len(history) >= 48 else pd.DataFrame())


def company_page(symbol: str, record: dict) -> dict:
    info = record["info"]
    cards = [c for c in glance(record) if c["value"] != "N/A"]
    return {
        "name": record["name"],
        "sector": info.get("sector", ""),
        "industry": info.get("industry", ""),
        "hq": record["hq"],
        "as_of": record["as_of"],
        "about": _first_sentence(info["longBusinessSummary"], 260),
        "cards": [{key: c[key] for key in ("label", "value", "hint")} for c in cards],
        "valuation": valuation_note(info),
        "risk": risk_line(info),
        "margin": info.get("profitMargins"),
        "pe": info.get("trailingPE"),
        "growth": info.get("revenueGrowth"),
    }


def company_deck(symbol: str, record: dict) -> bytes:
    info = record["info"]
    history = price_history(record)
    snapshot = {
        "ticker": symbol, "name": record["name"], "sector": info.get("sector", ""),
        "industry": info.get("industry", ""), "summary": _first_sentence(info["longBusinessSummary"], 260),
        "price": info.get("currentPrice"), "change_pct": info.get("regularMarketChangePercent"),
        "market_cap": info.get("marketCap"), "employees": info.get("fullTimeEmployees"),
        "website": info.get("website", ""), "country": info.get("country", ""), "history": history, "info": info,
    }
    return build_company_deck(symbol, snapshot, glance(record), {}).getvalue()


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def build(out: Path, decks: bool = True) -> tuple[int, int]:
    companies = load_companies()
    terms = load_terms()
    shutil.copytree(ROOT / "site", out, dirs_exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    write_json(out / "data" / "companies.json", {s: company_page(s, r) for s, r in companies.items()})
    write_json(out / "data" / "concepts.json", {t["id"]: {k: t.get(k) for k in TERM_FIELDS} for t in terms})
    if decks:
        (out / "decks").mkdir(exist_ok=True)
        with ProcessPoolExecutor(4) as pool:
            for symbol, deck in zip(companies, pool.map(company_deck, companies, companies.values(), chunksize=20)):
                (out / "decks" / f"{symbol}.pptx").write_bytes(deck)
        for term in terms:
            (out / "decks" / f"{term['id']}.pptx").write_bytes(build_concept_deck(term).getvalue())
    return len(companies), len(terms)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build the FinLens website")
    parser.add_argument("--no-decks", action="store_true", help="Skip the PowerPoint files for a quick preview")
    args = parser.parse_args()
    print("Built %d companies and %d concepts into _site/" % build(ROOT / "_site", decks=not args.no_decks))
