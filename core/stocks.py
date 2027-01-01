"""Ticker universe loaders and search helpers."""

from __future__ import annotations

import csv
from typing import Callable, TypeVar

from core.config import DATA_DIR

F = TypeVar("F", bound=Callable)

SP500_FIELDS = ("symbol", "name", "sector", "sub_industry", "hq", "date_added", "cik")
US_FIELDS = ("symbol", "name", "exchange")


def _cache_data(func: F) -> F:
    """Apply st.cache_data when Streamlit is available without requiring a runtime."""
    try:
        import streamlit as st

        return st.cache_data(show_spinner=False)(func)
    except Exception:
        return func


def _read_csv(path, fields: tuple[str, ...]) -> list[dict]:
    try:
        with path.open("r", newline="", encoding="utf-8-sig") as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames:
                return []
            rows = []
            for raw in reader:
                row = {field: (raw.get(field) or "").strip() for field in fields}
                if row["symbol"]:
                    rows.append(row)
            return rows
    except (OSError, UnicodeError, csv.Error, ValueError):
        return []


@_cache_data
def _load_sp500_cached() -> list[dict]:
    return _read_csv(DATA_DIR / "sp500.csv", SP500_FIELDS)


@_cache_data
def _load_us_cached() -> list[dict]:
    return _read_csv(DATA_DIR / "us_tickers.csv", US_FIELDS)


def load_sp500() -> list[dict]:
    """Return S&P 500 constituents with symbol, name, sector, sub_industry, hq, date_added."""
    return list(_load_sp500_cached())


def load_all_us_tickers() -> list[dict]:
    """Return all US-listed tickers with symbol, name, exchange."""
    return list(_load_us_cached())


def _match_rank(row: dict, needle: str) -> int | None:
    symbol = (row.get("symbol") or "").lower()
    name = (row.get("name") or "").lower()
    if symbol.startswith(needle):
        return 0
    if needle in symbol:
        return 1
    if name.startswith(needle):
        return 2
    if needle in name:
        return 3
    return None


def search_stocks(query: str = "", include_all: bool = False, limit: int = 20) -> list[dict]:
    """Search S&P 500 first, then all US tickers if include_all, deduped by symbol."""
    if limit <= 0:
        return []
    needle = (query or "").strip().lower()
    groups = [load_sp500()]
    if include_all:
        groups.append(load_all_us_tickers())

    seen: set[str] = set()
    results: list[dict] = []
    for group in groups:
        matches = []
        for row in group:
            symbol = row.get("symbol", "")
            if symbol in seen:
                continue
            rank = 0 if not needle else _match_rank(row, needle)
            if rank is not None:
                matches.append((rank, row))
        matches.sort(key=lambda item: item[0])
        for _, row in matches:
            symbol = row["symbol"]
            if symbol in seen:
                continue
            seen.add(symbol)
            results.append(dict(row))
            if len(results) >= limit:
                return results
    return results


def symbol_for_yahoo(symbol: str) -> str:
    """Convert a dot-class ticker to Yahoo Finance format (BRK.B -> BRK-B)."""
    return (symbol or "").strip().replace(".", "-")


def format_stock_label(stock: dict) -> str:
    """Build a compact display label such as 'AAPL · Apple Inc.'."""
    symbol = (stock.get("symbol") or "").strip()
    name = (stock.get("name") or "").strip()
    if symbol and name:
        return f"{symbol} · {name}"
    return symbol or name


def stock_count(include_all: bool = False) -> int:
    """Return the number of indexed tickers."""
    if not include_all:
        return len(load_sp500())
    seen = {row["symbol"] for row in load_sp500()}
    seen.update(row["symbol"] for row in load_all_us_tickers())
    return len(seen)
