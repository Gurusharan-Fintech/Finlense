"""Refresh data/us_tickers.csv from the NASDAQ Trader symbol directory."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "us_tickers.csv"
FIELDS = ["symbol", "name", "exchange"]
BASE = "https://www.nasdaqtrader.com/dynamic/SymDir/"

EXCHANGE_MAP = {
    "N": "NYSE",
    "A": "NYSE American",
    "P": "NYSE Arca",
    "Z": "Cboe BZX",
    "Q": "NASDAQ",
    "V": "IEX",
    "F": "NYSE National",
    "M": "Cboe EDGA",
}


def _fetch(filename: str) -> list[str]:
    resp = requests.get(
        BASE + filename,
        timeout=20,
        headers={"User-Agent": "Mozilla/5.0 (FinLens AI data refresh)"},
    )
    resp.raise_for_status()
    return resp.text.splitlines()


def _is_etf_name(name: str) -> bool:
    upper = name.upper()
    return " ETF" in upper or upper.startswith("ETF ") or " EXCHANGE TRADED FUND" in upper


def _parse(lines: list[str], kind: str) -> list[dict]:
    rows: list[dict] = []
    for line in lines[1:]:
        parts = line.split("|")
        if len(parts) < 8:
            continue
        if parts[0].startswith("File Creation Time"):
            continue
        if kind == "nasdaq":
            symbol, name, _category, test_issue, _financial, _lot, etf, _nextshares = parts[:8]
            exchange = "NASDAQ"
        else:
            symbol, name, exchange_code, _cqs, etf, _lot, test_issue, _nasdaq = parts[:8]
            exchange = EXCHANGE_MAP.get(exchange_code.strip().upper(), exchange_code.strip() or "US")
        symbol = symbol.strip()
        name = name.strip()
        if not symbol or not name:
            continue
        if test_issue.strip().upper() == "Y" or etf.strip().upper() == "Y":
            continue
        if _is_etf_name(name):
            continue
        rows.append({"symbol": symbol, "name": name, "exchange": exchange})
    return rows


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    seen: set[str] = set()
    sources_ok = 0
    for filename, kind in (("nasdaqlisted.txt", "nasdaq"), ("otherlisted.txt", "other")):
        try:
            parsed = _parse(_fetch(filename), kind)
            sources_ok += 1
            for row in parsed:
                if row["symbol"] not in seen:
                    seen.add(row["symbol"])
                    rows.append(row)
        except Exception as exc:
            print(f"{filename} failed: {type(exc).__name__}: {exc}", file=sys.stderr)

    if sources_ok == 0:
        print("No NASDAQ Trader lists available; writing empty header-only CSV.", file=sys.stderr)

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} US ticker rows to {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
