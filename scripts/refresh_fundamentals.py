"""Build data/fundamentals.json from official SEC filings (free to reuse, cite the SEC).

Usage: python scripts/refresh_fundamentals.py [SYMBOL ...]
Companies that fail keep their previous data.
"""

from __future__ import annotations

import gzip
import json
import os
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.stocks import load_sp500, symbol_for_yahoo

OUT = ROOT / "data" / "fundamentals.json"
ANNUAL, QUARTER = ("10-K", "10-K/A"), ("10-Q", "10-Q/A")
# First tag that reports the newest period wins. Total revenue must come before contract revenue.
FLOWS = {
    "revenue": (
        "RevenuesNetOfInterestExpense", "Revenues", "BankRevenue", "RegulatedAndUnregulatedOperatingRevenue",
        "LeaseRevenue", "RevenueFromContractWithCustomerExcludingAssessedTax",
        "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet",
    ),
    "net_income": ("NetIncomeLoss", "NetIncomeLossAvailableToCommonStockholdersBasic", "ProfitLoss"),
    "operating_income": ("OperatingIncomeLoss",),
    "operating_cash": (
        "NetCashProvidedByUsedInOperatingActivities", "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
    ),
    "capex": ("PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"),
}
BALANCES = {
    "assets": ("Assets",),
    "equity": ("StockholdersEquity", "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest"),
    "long_term_debt": ("LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"),
    "cash": ("CashAndCashEquivalentsAtCarryingValue",),
}
_pace = threading.Lock()


def get_json(url: str) -> dict:
    with _pace:
        time.sleep(0.15)  # the SEC allows 10 requests a second
    request = urllib.request.Request(
        url, headers={"User-Agent": "education-data-research/1.0", "Accept-Encoding": "gzip"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read()
    return json.loads(gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body)


def periods(gaap: dict, tag: str, unit: str, forms: tuple, low: int, high: int) -> dict:
    """{(start, end): value}, taking the latest filing for each period. 'fy' and 'fp' describe the filing, so unused."""
    best: dict = {}
    for fact in gaap.get(tag, {}).get("units", {}).get(unit, []):
        start = fact.get("start")
        days = (date.fromisoformat(fact["end"]) - date.fromisoformat(start)).days if start else 0
        key = (start, fact["end"])
        if fact["form"] in forms and low <= days <= high and (key not in best or fact["filed"] >= best[key][0]):
            best[key] = (fact["filed"], fact["val"])
    return {key: value for key, (_, value) in best.items()}


def pick(gaap: dict, tags: tuple, unit: str, forms: tuple, low: int, high: int) -> tuple[str, dict]:
    """The first tag covering the newest period. One tag per series, so a definition never changes midway."""
    found = {tag: periods(gaap, tag, unit, forms, low, high) for tag in tags}
    found = {tag: values for tag, values in found.items() if values}
    if not found:
        return "", {}
    newest = max(end for values in found.values() for _, end in values)
    tag = next(tag for tag in found if any(end == newest for _, end in found[tag]))
    return tag, found[tag]


def add_revenue_totals(gaap: dict) -> None:
    """Banks and landlords tag only part of their sales as contract revenue. Build the real total for them."""
    def facts(tag: str) -> list[dict]:
        return gaap.get(tag, {}).get("units", {}).get("USD", [])

    fees = {(f["accn"], f["start"], f["end"]): f["val"] for f in facts("NoninterestIncome")}
    bank = [
        {**f, "val": f["val"] + fees[f["accn"], f["start"], f["end"]]}
        for f in facts("InterestIncomeExpenseNet") if (f["accn"], f["start"], f["end"]) in fees
    ]
    contract = {
        (f["accn"], f["start"], f["end"]): f["val"] for f in facts("RevenueFromContractWithCustomerExcludingAssessedTax")
    }
    rent = [f for f in facts("OperatingLeaseLeaseIncome") if f["val"] > contract.get((f["accn"], f["start"], f["end"]), 0)]
    gaap["BankRevenue"] = {"units": {"USD": bank}}
    # Only landlords: elsewhere a little rent sits beside contract revenue under another tag
    gaap["LeaseRevenue"] = {"units": {"USD": rent if contract or "RealEstateInvestmentPropertyNet" in gaap else []}}


def quarters(gaap: dict, tags: tuple) -> dict[str, float]:
    """{quarter end: value}. The fourth quarter is the year minus its first nine months."""
    tag, _ = pick(gaap, tags, "USD", ANNUAL + QUARTER, 80, 380)
    result = {end: value for (_, end), value in periods(gaap, tag, "USD", QUARTER, 80, 100).items()}
    nine = {start: value for (start, _), value in periods(gaap, tag, "USD", QUARTER, 255, 290).items()}
    for (start, end), value in periods(gaap, tag, "USD", ANNUAL, 350, 380).items():
        if start in nine:
            result[end] = value - nine[start]
    return result


def summarise(facts: dict, filings: dict) -> dict:
    """Turn one company's SEC files into what the dashboard shows. Missing figures are None, never guessed."""
    gaap = facts["facts"].get("us-gaap", {})
    add_revenue_totals(gaap)
    flows = {name: pick(gaap, tags, "USD", ANNUAL, 350, 380)[1] for name, tags in FLOWS.items()}
    flows = {name: {end: value for (_, end), value in values.items()} for name, values in flows.items()}
    eps = {end: value for (_, end), value in pick(gaap, ("EarningsPerShareDiluted",), "USD/shares", ANNUAL, 350, 380)[1].items()}
    years = sorted(flows["net_income"])[-5:]
    annual = [{"end": end, **{name: values.get(end) for name, values in flows.items()}} for end in years]

    balance_all = {name: pick(gaap, tags, "USD", ANNUAL + QUARTER, 0, 0)[1] for name, tags in BALANCES.items()}
    balance_end = max((end for _, end in balance_all["assets"]), default=None)
    balance = {name: values.get((None, balance_end)) for name, values in balance_all.items()}

    revenue_q, income_q = quarters(gaap, FLOWS["revenue"]), quarters(gaap, FLOWS["net_income"])
    quarter_ends = sorted(income_q)[-8:]
    recent = filings["filings"]["recent"]
    rows = list(zip(recent["form"], recent["filingDate"], recent["reportDate"], recent["accessionNumber"], recent["primaryDocument"]))
    cik = int(filings["cik"])
    latest = {}
    for form, filed, report, accession, document in rows:
        if form in ("10-K", "10-Q", "8-K") and form not in latest:
            folder = accession.replace("-", "")
            latest[form] = {
                "filed": filed, "period": report,
                "url": f"https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{document}",
            }
    newest = next((row for row in rows if row[0] in ("10-K", "10-Q")), None)
    known = {fact["accn"] for tag in gaap.values() for unit in tag["units"].values() for fact in unit}
    return {
        "cik": cik,
        "exchange": next((name for name in filings["exchanges"] if name), ""),
        "annual": annual,
        "eps": {"end": max(eps), "value": eps[max(eps)]} if eps else None,
        "balance": {"end": balance_end, **balance},
        "quarters": [{"end": end, "revenue": revenue_q.get(end), "net_income": income_q[end]} for end in quarter_ends],
        "filings": latest,
        # The SEC's data service sometimes lacks a filing that exists. Say so instead of looking current.
        "missing_period": newest[2] if newest and newest[3] not in known else None,
    }


def fetch(row: dict) -> tuple[str, dict | None]:
    symbol = symbol_for_yahoo(row["symbol"])
    try:
        cik = int(row["cik"])
        facts = get_json(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
        filings = get_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
        return symbol, summarise(facts, filings)
    except Exception as exc:
        print(f"FAIL {symbol}: {type(exc).__name__}: {exc}", flush=True)
        return symbol, None


def main() -> int:
    wanted = set(sys.argv[1:])
    rows = [row for row in load_sp500() if not wanted or symbol_for_yahoo(row["symbol"]) in wanted]
    data = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {}
    with ThreadPoolExecutor(4) as pool:
        fresh = dict(pool.map(fetch, rows))
    data.update({symbol: record for symbol, record in fresh.items() if record})
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    os.replace(tmp, OUT)
    failed = sum(record is None for record in fresh.values())
    print(f"{len(fresh) - failed} of {len(rows)} companies updated, {failed} failed")
    return 1 if failed > max(1, len(rows) // 10) else 0


if __name__ == "__main__":
    raise SystemExit(main())
