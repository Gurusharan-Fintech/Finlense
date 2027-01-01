"""Build the public website into _site/ from site/ and data/. Works offline.

Usage: python scripts/build_site.py [--no-decks]
Preview: python -m http.server -d _site
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.concept_ppt import build_concept_deck
from core.ppt import build_filing_deck
from core.stocks import load_sp500, symbol_for_yahoo
from core.terms import load_terms

TERM_FIELDS = (
    "id", "term", "category", "difficulty", "one_liner", "explanation", "example", "formula",
    "common_mistake", "related", "quiz", "sources",
)



def money(value: float) -> str:
    size = abs(value)
    for unit, name in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
        if size >= unit:
            return f"{'-' if value < 0 else ''}${size / unit:.1f} {name}"
    return f"{'-' if value < 0 else ''}${size:,.0f}"


def day(iso: str) -> str:
    when = date.fromisoformat(iso)
    return f"{when.day} {when:%B %Y}"


def year_earlier(rows: list[dict], row: dict) -> dict | None:
    """The same quarter one year before. Found by date, because a quarter can be missing."""
    end = date.fromisoformat(row["end"])
    return next((r for r in rows if 350 <= (end - date.fromisoformat(r["end"])).days <= 380), None)


def key_figures(accounts: dict) -> dict:
    """Margin, growth, debt and cash. None when the filings do not give both numbers needed."""
    rows, annual, balance = accounts["quarters"], accounts["annual"], accounts["balance"]
    last = rows[-4:]
    span = (date.fromisoformat(last[-1]["end"]) - date.fromisoformat(last[0]["end"])).days if len(last) == 4 else 0
    if 260 <= span <= 285 and all(row["revenue"] for row in last):
        sales, profit, period = sum(r["revenue"] for r in last), sum(r["net_income"] for r in last), "the last four quarters"
    elif annual:
        sales, profit, period = annual[-1]["revenue"], annual[-1]["net_income"], "the last reported year"
    elif rows:
        sales, profit, period = rows[-1]["revenue"], rows[-1]["net_income"], "the latest quarter"
    else:
        sales, profit, period = None, None, ""
    before = year_earlier(rows, rows[-1]) if rows else None
    growth = rows[-1]["revenue"] / before["revenue"] - 1 if before and before["revenue"] and rows[-1]["revenue"] else None
    equity, debt = balance.get("equity"), balance.get("long_term_debt")
    year = annual[-1] if annual else {}
    free_cash = year["operating_cash"] - year["capex"] if year.get("operating_cash") is not None and year.get("capex") is not None else None
    return {
        "sales": sales, "profit": profit, "period": period, "growth": growth, "free_cash": free_cash,
        "margin": profit / sales if sales and profit is not None else None,
        "debt_ratio": debt / equity if debt is not None and equity and equity > 0 else None,
    }


def cards(accounts: dict, k: dict) -> list[dict]:
    """Key numbers with a plain sentence each. A figure the company does not report gets no card."""
    found = []
    def add(label, value, hint):
        found.append({"label": label, "value": value, "hint": hint})
    if k["sales"]:
        add("Sales", money(k["sales"]), f"Everything customers paid in {k['period']}.")
    if k["profit"] is not None:
        add("Profit" if k["profit"] >= 0 else "Loss", money(abs(k["profit"])), f"What was {'left after all costs' if k['profit'] >= 0 else 'lost'} in {k['period']}.")
    if k["margin"] is not None:
        hint = f"Keeps {k['margin'] * 100:.0f} cents of every $1 of sales." if k["margin"] >= 0 else "Spends more than it earns on each $1 of sales."
        add("Profit margin", f"{k['margin'] * 100:.1f}%", hint)
    if k["growth"] is not None:
        add("Sales growth", f"{k['growth'] * 100:+.1f}%", "Latest quarter compared with the same quarter a year earlier.")
    if k["debt_ratio"] is not None:
        add("Long-term debt to equity", f"{k['debt_ratio']:.2f}x", f"Owes ${k['debt_ratio']:.2f} in long-term debt for every $1 that belongs to shareholders.")
    if k["free_cash"] is not None:
        add("Free cash flow", money(k["free_cash"]), f"Cash {'left' if k['free_cash'] >= 0 else 'used up'} last year after running the business and buying equipment.")
    if accounts["eps"]:
        eps = accounts["eps"]["value"]
        add("Earnings per share", f"{'-' if eps < 0 else ''}${abs(eps):.2f}", f"{'Loss' if eps < 0 else 'Profit'} for each share in the year to {day(accounts['eps']['end'])}.")
    if accounts["balance"].get("cash") is not None:
        add("Cash", money(accounts["balance"]["cash"]), f"Cash and similar on {day(accounts['balance']['end'])}.")
    return found


def risk_line(k: dict) -> str:
    """One plain thing that could go wrong, from the most pressing reported number."""
    margin, growth, debt = k["margin"], k["growth"], k["debt_ratio"]
    if margin is not None and margin < 0:
        return "It spends more than it earns, so it needs savings, loans or new investors."
    if growth is not None and growth < 0:
        return f"Sales shrank {abs(growth) * 100:.1f}% in the latest quarter compared with a year earlier."
    if debt is not None and debt > 2:
        return f"It owes ${debt:.2f} in long-term debt for every $1 that belongs to shareholders, and lenders get paid first."
    if margin is not None and margin < 0.05:
        return f"It keeps only {margin * 100:.1f} cents of each $1 of sales, so small cost rises hurt."
    if growth is not None:
        return f"Sales grew {growth * 100:.1f}% in the latest quarter compared with a year earlier. That pace may not last."
    return "The filings give too few figures to name one. Read the risk section of its annual report."


def load_companies() -> dict[str, dict]:
    """Everything one company page shows, biggest sales first."""
    accounts = json.loads((ROOT / "data" / "fundamentals.json").read_text(encoding="utf-8"))
    profiles = json.loads((ROOT / "data" / "profiles.json").read_text(encoding="utf-8"))
    pages = {}
    for row in load_sp500():
        symbol = symbol_for_yahoo(row["symbol"])
        if symbol not in accounts:
            continue
        record, profile = accounts[symbol], profiles.get(symbol, {})
        k = key_figures(record)
        exchange = {"Nasdaq": "NASDAQ", "CBOE": "CBOE"}.get(record["exchange"], "NYSE")
        pages[symbol] = {
            "name": row["name"], "sector": row["sector"], "industry": row["sub_industry"], "hq": row["hq"],
            "about": profile.get("about") or f"{row['name']} is a {row['sub_industry']} company based in {row['hq']}.",
            "source": profile.get("source", ""), "website": profile.get("website", ""), "investors": profile.get("investors", ""),
            "chart": f"{exchange}:{row['symbol']}", "as_of": record["balance"]["end"], "missing_period": record["missing_period"],
            "cards": cards(record, k), "risk": risk_line(k), "margin": k["margin"], "growth": k["growth"], "sales": k["sales"] or 0,
            "annual": record["annual"], "quarters": record["quarters"][-5:], "balance": record["balance"], "filings": record["filings"],
        }
    return dict(sorted(pages.items(), key=lambda item: -item[1]["sales"]))


def company_deck(symbol: str, page: dict) -> bytes:
    return build_filing_deck(symbol, page).getvalue()


def write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")


def build(out: Path, decks: bool = True) -> tuple[int, int]:
    companies = load_companies()
    terms = load_terms()
    shutil.copytree(ROOT / "site", out, dirs_exist_ok=True)
    (out / "data").mkdir(exist_ok=True)
    write_json(out / "data" / "companies.json", companies)
    write_json(out / "data" / "concepts.json", {t["id"]: {k: t.get(k) for k in TERM_FIELDS} for t in terms})
    shutil.copy(ROOT / "data" / "concept_groups.json", out / "data")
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
