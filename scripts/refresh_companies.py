"""Fetch S&P 500 facts from Yahoo Finance into data/companies.json.

Usage: python scripts/refresh_companies.py
Companies that fail keep their previous facts and date, so a rate limit never empties the site.
"""

from __future__ import annotations

import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import yfinance as yf

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.stocks import load_sp500, symbol_for_yahoo

OUT = ROOT / "data" / "companies.json"
FIELDS = (
    "currency", "sector", "industry", "longBusinessSummary", "currentPrice", "marketCap", "trailingPE", "forwardPE",
    "priceToBook", "pegRatio", "revenueGrowth", "profitMargins", "operatingMargins", "debtToEquity",
    "dividendYield", "trailingAnnualDividendYield", "totalRevenue", "netIncomeToCommon", "freeCashflow", "beta",
    "fullTimeEmployees", "website", "country", "regularMarketChangePercent",
)


def weekly_closes(symbols: list[str]) -> dict[str, list]:
    """One year of closing prices, every fifth trading day, as [date, close] pairs."""
    prices = yf.download(symbols, period="1y", auto_adjust=True, progress=False, threads=4)["Close"]
    return {s: [[d.date().isoformat(), round(float(c), 2)] for d, c in prices[s].dropna().iloc[::-5].iloc[::-1].items()] for s in prices}


def fetch(row: dict) -> tuple[str, dict | None]:
    symbol = symbol_for_yahoo(row["symbol"])
    try:
        info = yf.Ticker(symbol).info or {}
    except Exception as exc:
        print(f"FAIL {symbol}: {type(exc).__name__}", flush=True)
        return symbol, None
    if not info.get("longBusinessSummary"):
        print(f"FAIL {symbol}: no profile returned", flush=True)
        return symbol, None
    facts = {key: info[key] for key in FIELDS if info.get(key) is not None}
    return symbol, {"name": row["name"], "hq": row["hq"], "as_of": date.today().isoformat(), "info": facts}


def main() -> int:
    rows = load_sp500()
    old = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    with ThreadPoolExecutor(4) as pool:
        fresh = dict(pool.map(fetch, rows))
    closes = weekly_closes(list(fresh))
    for symbol, facts in fresh.items():
        if facts:
            facts["closes"] = closes.get(symbol) or old.get(symbol, {}).get("closes", [])
    companies = {symbol: facts or old.get(symbol) for symbol, facts in fresh.items()}
    companies = {symbol: facts for symbol, facts in companies.items() if facts}
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(companies, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, OUT)
    failed = sum(facts is None for facts in fresh.values())
    print(f"{len(companies)} of {len(rows)} companies saved, {failed} failed this run")
    return 1 if failed > len(rows) // 10 else 0


if __name__ == "__main__":
    raise SystemExit(main())
