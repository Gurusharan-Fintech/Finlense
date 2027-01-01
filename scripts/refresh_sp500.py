"""Refresh data/sp500.csv from the public S&P 500 constituent list."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "sp500.csv"
FIELDS = ["symbol", "name", "sector", "sub_industry", "hq", "date_added", "cik"]

WIKI_URL = "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies"
FALLBACK_CSV = (
    "https://raw.githubusercontent.com/datasets/s-and-p-500-companies/"
    "main/data/constituents.csv"
)

# Real, well-known S&P 500 tickers used only if every network source fails.
CURATED = [
    ("AAPL", "Apple Inc."), ("MSFT", "Microsoft Corporation"), ("NVDA", "NVIDIA Corporation"),
    ("AMZN", "Amazon.com, Inc."), ("GOOGL", "Alphabet Inc."), ("GOOG", "Alphabet Inc."),
    ("META", "Meta Platforms, Inc."), ("TSLA", "Tesla, Inc."), ("BRK.B", "Berkshire Hathaway Inc."),
    ("UNH", "UnitedHealth Group Incorporated"), ("JNJ", "Johnson & Johnson"),
    ("XOM", "Exxon Mobil Corporation"), ("JPM", "JPMorgan Chase & Co."),
    ("V", "Visa Inc."), ("PG", "The Procter & Gamble Company"), ("MA", "Mastercard Incorporated"),
    ("HD", "The Home Depot, Inc."), ("CVX", "Chevron Corporation"), ("MRK", "Merck & Co., Inc."),
    ("ABBV", "AbbVie Inc."), ("PEP", "PepsiCo, Inc."), ("KO", "The Coca-Cola Company"),
    ("PFE", "Pfizer Inc."), ("BAC", "Bank of America Corporation"), ("TMO", "Thermo Fisher Scientific Inc."),
    ("COST", "Costco Wholesale Corporation"), ("CSCO", "Cisco Systems, Inc."),
    ("MCD", "McDonald's Corporation"), ("DIS", "The Walt Disney Company"),
    ("WMT", "Walmart Inc."), ("CRM", "Salesforce, Inc."), ("AMD", "Advanced Micro Devices, Inc."),
    ("ABT", "Abbott Laboratories"), ("DHR", "Danaher Corporation"), ("LIN", "Linde plc"),
    ("WFC", "Wells Fargo & Company"), ("INTC", "Intel Corporation"), ("TXN", "Texas Instruments Incorporated"),
    ("PM", "Philip Morris International Inc."), ("COP", "ConocoPhillips"),
    ("CAT", "Caterpillar Inc."), ("BA", "The Boeing Company"), ("UNP", "Union Pacific Corporation"),
    ("AMGN", "Amgen Inc."), ("IBM", "International Business Machines Corporation"),
    ("GS", "The Goldman Sachs Group, Inc."), ("HON", "Honeywell International Inc."),
    ("SPGI", "S&P Global Inc."), ("QCOM", "QUALCOMM Incorporated"), ("CVS", "CVS Health Corporation"),
    ("LMT", "Lockheed Martin Corporation"), ("MDT", "Medtronic plc"), ("AXP", "American Express Company"),
    ("GE", "GE Aerospace"), ("MS", "Morgan Stanley"), ("ISRG", "Intuitive Surgical, Inc."),
    ("BLK", "BlackRock, Inc."), ("BKNG", "Booking Holdings Inc."), ("SYK", "Stryker Corporation"),
    ("GILD", "Gilead Sciences, Inc."), ("ADI", "Analog Devices, Inc."), ("VRTX", "Vertex Pharmaceuticals Incorporated"),
    ("TJX", "The TJX Companies, Inc."), ("PGR", "The Progressive Corporation"),
    ("MMC", "Marsh & McLennan Companies, Inc."), ("SCHW", "The Charles Schwab Corporation"),
    ("SO", "The Southern Company"), ("BDX", "Becton, Dickinson and Company"),
    ("C", "Citigroup Inc."), ("DUK", "Duke Energy Corporation"), ("ZTS", "Zoetis Inc."),
    ("AJG", "Arthur J. Gallagher & Co."), ("MO", "Altria Group, Inc."), ("NOW", "ServiceNow, Inc."),
    ("EQIX", "Equinix, Inc."), ("ICE", "Intercontinental Exchange, Inc."), ("SHW", "The Sherwin-Williams Company"),
    ("AON", "Aon plc"), ("APD", "Air Products and Chemicals, Inc."), ("MPC", "Marathon Petroleum Corporation"),
    ("CSX", "CSX Corporation"), ("NOC", "Northrop Grumman Corporation"), ("PSX", "Phillips 66"),
    ("MCK", "McKesson Corporation"), ("VLO", "Valero Energy Corporation"), ("CME", "CME Group Inc."),
    ("REGN", "Regeneron Pharmaceuticals, Inc."), ("BSX", "Boston Scientific Corporation"),
    ("PANW", "Palo Alto Networks, Inc."), ("KLAC", "KLA Corporation"),
    ("ETN", "Eaton Corporation plc"), ("SLB", "Schlumberger Limited"), ("CDNS", "Cadence Design Systems, Inc."),
    ("MU", "Micron Technology, Inc."), ("CB", "Chubb Limited"), ("CI", "The Cigna Group"),
    ("SNPS", "Synopsys, Inc."), ("MAR", "Marriott International, Inc."), ("SRE", "Sempra"),
    ("AEP", "American Electric Power Company, Inc."),
    ("FDX", "FedEx Corporation"), ("EMR", "Emerson Electric Co."),
]


def _from_wikipedia() -> list[dict]:
    tables = pd.read_html(WIKI_URL, storage_options={"User-Agent": "Mozilla/5.0"})
    table = tables[0]
    rename = {
        "Symbol": "symbol",
        "Security": "name",
        "GICS Sector": "sector",
        "GICS Sub-Industry": "sub_industry",
        "Headquarters Location": "hq",
        "Date added": "date_added",
        "CIK": "cik",
    }
    table = table.rename(columns=rename)
    rows = []
    for rec in table[FIELDS].to_dict("records"):
        symbol = str(rec["symbol"] or "").strip().replace(" ", "")
        if not symbol or symbol.lower() == "nan":
            continue
        rows.append({k: ("" if pd.isna(v) else str(v).strip()) for k, v in rec.items()})
    return rows


def _from_fallback_csv() -> list[dict]:
    df = pd.read_csv(FALLBACK_CSV, storage_options={"User-Agent": "Mozilla/5.0"})
    rename = {"Symbol": "symbol", "Name": "name", "Sector": "sector"}
    df = df.rename(columns=rename)
    rows = []
    for rec in df.to_dict("records"):
        symbol = str(rec.get("symbol", "") or "").strip().replace(" ", "")
        if not symbol or symbol.lower() == "nan":
            continue
        rows.append(
            {
                "symbol": symbol,
                "name": "" if pd.isna(rec.get("name")) else str(rec.get("name")).strip(),
                "sector": "" if pd.isna(rec.get("sector")) else str(rec.get("sector")).strip(),
                "sub_industry": "",
                "hq": "",
                "date_added": "",
            }
        )
    return rows


def _curated() -> list[dict]:
    return [
        {
            "symbol": sym,
            "name": name,
            "sector": "",
            "sub_industry": "",
            "hq": "",
            "date_added": "",
        }
        for sym, name in CURATED
    ]


def main() -> int:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    source = "curated"
    for label, fn in (("Wikipedia", _from_wikipedia), ("datasets/s-and-p-500-companies", _from_fallback_csv)):
        try:
            candidate = fn()
            if len(candidate) >= 400:
                rows = candidate
                source = label
                break
        except Exception as exc:
            print(f"{label} source failed: {type(exc).__name__}: {exc}", file=sys.stderr)
    if not rows:
        rows = _curated()

    seen: set[str] = set()
    unique = []
    for row in rows:
        if row["symbol"] not in seen:
            seen.add(row["symbol"])
            unique.append(row)

    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(unique)
    print(f"Wrote {len(unique)} S&P 500 rows to {OUT} (source: {source})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
