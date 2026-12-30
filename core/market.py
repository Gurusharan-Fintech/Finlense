"""Cached Yahoo Finance loaders and plain formatters for FinLens AI.

yfinance is unofficial and often returns missing fields, MultiIndex columns,
or None. Every loader here degrades to an empty container rather than raising.
"""

from __future__ import annotations

import math
from datetime import date, datetime

import pandas as pd
import streamlit as st
import yfinance as yf

_PRICE_COLUMNS = ["Date", "Open", "High", "Low", "Close", "Volume"]
_FINANCIAL_KEYS = {
    "annual_income": "financials",
    "annual_balance": "balance_sheet",
    "annual_cashflow": "cashflow",
}
_PERIOD_ALIASES = {
    "1d": "1d",
    "5d": "5d",
    "1m": "1mo",
    "1mo": "1mo",
    "1month": "1mo",
    "3m": "3mo",
    "3mo": "3mo",
    "6m": "6mo",
    "6mo": "6mo",
    "ytd": "ytd",
    "1y": "1y",
    "2y": "2y",
    "5y": "5y",
    "10y": "10y",
    "max": "max",
}


def _clean_ticker(ticker) -> str:
    if ticker is None:
        return ""
    return str(ticker).strip().upper()


def _normalize_period(period) -> str:
    key = str(period or "1y").strip().lower()
    return _PERIOD_ALIASES.get(key, key)


def _to_float(value):
    try:
        if value is None or isinstance(value, bool):
            return None
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _to_int(value):
    num = _to_float(value)
    if num is None:
        return None
    return int(round(num))


def _empty_price_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=_PRICE_COLUMNS)


def _empty_financials() -> dict:
    return {key: pd.DataFrame() for key in _FINANCIAL_KEYS}


def _has_usable_info(info: dict) -> bool:
    """Ignore Yahoo placeholders such as {'trailingPegRatio': None}."""
    keys = (
        "shortName",
        "longName",
        "sector",
        "industry",
        "currency",
        "longBusinessSummary",
        "marketCap",
        "trailingPE",
        "currentPrice",
    )
    return any(info.get(key) not in (None, "", 0) for key in keys)


def _flatten_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Reduce MultiIndex columns to plain string labels."""
    if isinstance(df.columns, pd.MultiIndex):
        known = {"open", "high", "low", "close", "volume", "adj close"}
        scored = []
        for level in range(df.columns.nlevels):
            values = [str(v).strip().lower() for v in df.columns.get_level_values(level)]
            score = sum(1 for v in values if v in known)
            scored.append((score, -level, level))
        chosen = max(scored)[2]
        df = df.copy()
        df.columns = df.columns.get_level_values(chosen)
    df = df.copy()
    df.columns = [
        str(col[0] if isinstance(col, tuple) and len(col) == 1 else col).strip()
        for col in df.columns
    ]
    return df


def _looks_like_period(value) -> bool:
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return True
    text = str(value or "").strip()
    return len(text) >= 4 and text[:4].isdigit()


def _clean_period_label(value) -> str:
    if isinstance(value, (datetime, date, pd.Timestamp)):
        return pd.Timestamp(value).strftime("%Y-%m-%d")
    text = str(value or "").strip()
    if len(text) >= 10 and text[:4].isdigit() and text[4] == "-":
        return text[:10]
    return text


def _normalize_financial_frame(frame) -> pd.DataFrame:
    if frame is None or not isinstance(frame, pd.DataFrame) or frame.empty:
        return pd.DataFrame()
    try:
        df = frame.copy()
        if isinstance(df.columns, pd.MultiIndex):
            best_level = 0
            best_score = -1
            for level in range(df.columns.nlevels):
                score = sum(1 for v in df.columns.get_level_values(level) if _looks_like_period(v))
                if score > best_score:
                    best_score = score
                    best_level = level
            df.columns = df.columns.get_level_values(best_level)
        df.columns = [_clean_period_label(col) for col in df.columns]
        if isinstance(df.index, pd.MultiIndex):
            df.index = [
                " | ".join(str(part) for part in row if part is not None and str(part) != "")
                for row in df.index
            ]
        else:
            df.index = [str(item) for item in df.index]
        df = df.loc[:, ~df.columns.duplicated()]
        return df
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=900)
def load_price_history(ticker: str, period: str = "1y") -> pd.DataFrame:
    """Download daily OHLCV history, normalized to Date/Open/High/Low/Close/Volume."""
    symbol = _clean_ticker(ticker)
    if not symbol:
        return _empty_price_frame()
    try:
        raw = yf.download(
            symbol,
            period=_normalize_period(period),
            interval="1d",
            auto_adjust=False,
            progress=False,
            threads=False,
            timeout=15,
            multi_level_index=False,
        )
        if raw is None or not isinstance(raw, pd.DataFrame) or raw.empty:
            return _empty_price_frame()
        df = _flatten_columns(raw)
        if isinstance(df.index, pd.MultiIndex):
            df = df.droplevel(list(range(df.index.nlevels - 1)))
        if "Date" not in df.columns:
            df = df.reset_index()
        if "Date" not in df.columns:
            first_col = df.columns[0] if len(df.columns) else "Date"
            df = df.rename(columns={first_col: "Date"})
        df = df.loc[:, ~df.columns.duplicated()]
        for col in _PRICE_COLUMNS[1:]:
            if col not in df.columns:
                df[col] = pd.Series(dtype="float64")
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df[_PRICE_COLUMNS].dropna(subset=["Close"])
        if df.empty:
            return _empty_price_frame()
        return df.reset_index(drop=True)
    except Exception:
        return _empty_price_frame()


@st.cache_data(ttl=86400)
def load_company_info(ticker: str) -> dict:
    """Return Yahoo Finance company info as a plain dict, or {} on failure."""
    symbol = _clean_ticker(ticker)
    if not symbol:
        return {}
    try:
        info = yf.Ticker(symbol).info
        if not isinstance(info, dict):
            return {}
        return dict(info)
    except Exception:
        return {}


@st.cache_data(ttl=86400)
def load_financials(ticker: str) -> dict:
    """Return annual income, balance sheet, and cashflow with string labels."""
    symbol = _clean_ticker(ticker)
    result = _empty_financials()
    if not symbol:
        return result
    try:
        ticker_obj = yf.Ticker(symbol)
    except Exception:
        return result
    for key, attr in _FINANCIAL_KEYS.items():
        try:
            result[key] = _normalize_financial_frame(getattr(ticker_obj, attr))
        except Exception:
            result[key] = pd.DataFrame()
    return result


@st.cache_data(ttl=900)
def company_snapshot(ticker: str) -> dict:
    """Combine profile, 1y prices, and annual financials into one safe dict."""
    symbol = _clean_ticker(ticker)
    info = load_company_info(symbol) if symbol else {}
    history = load_price_history(symbol, "1y") if symbol else _empty_price_frame()
    financials = load_financials(symbol) if symbol else _empty_financials()

    closes = (
        history["Close"].dropna()
        if not history.empty and "Close" in history.columns
        else pd.Series(dtype="float64")
    )
    price = float(closes.iloc[-1]) if not closes.empty else _to_float(
        info.get("currentPrice") or info.get("regularMarketPrice")
    )
    if len(closes) > 1 and float(closes.iloc[-2]):
        previous = float(closes.iloc[-2])
        change = price - previous if price is not None else None
        change_pct = (change / previous * 100.0) if change is not None else None
    else:
        change = _to_float(info.get("regularMarketChange"))
        change_pct = _to_float(info.get("regularMarketChangePercent"))

    summary = str(info.get("longBusinessSummary") or info.get("shortBusinessSummary") or "")
    return {
        "ticker": symbol,
        "name": str(info.get("shortName") or info.get("longName") or symbol),
        "sector": str(info.get("sector") or ""),
        "industry": str(info.get("industry") or ""),
        "currency": str(info.get("currency") or ""),
        "website": str(info.get("website") or ""),
        "employees": _to_int(info.get("fullTimeEmployees")),
        "country": str(info.get("country") or ""),
        "summary": summary,
        "price": price,
        "change": change,
        "change_pct": change_pct,
        "market_cap": _to_float(info.get("marketCap")),
        "history": history,
        "info": info,
        "financials": financials,
        "available": _has_usable_info(info) or not history.empty,
    }


def _format_compact(value: float, prefix: str = "") -> str:
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    if magnitude >= 1e12:
        body = f"{magnitude / 1e12:.2f}T"
    elif magnitude >= 1e9:
        body = f"{magnitude / 1e9:.1f}B"
    elif magnitude >= 1e6:
        body = f"{magnitude / 1e6:.1f}M"
    elif magnitude >= 1e3:
        body = f"{magnitude / 1e3:.1f}K"
    elif magnitude == int(magnitude):
        body = f"{magnitude:,.0f}"
    else:
        body = f"{magnitude:,.2f}"
    return f"{sign}{prefix}{body}"


def format_market_cap(value) -> str:
    num = _to_float(value)
    if num is None or num < 0:
        return "N/A"
    return _format_compact(num, prefix="$")


def format_pct(value) -> str:
    """Format a percentage-point value, e.g. 12.4 -> '+12.4%'."""
    num = _to_float(value)
    if num is None:
        return "N/A"
    return f"{num:+.1f}%"


def format_number(value) -> str:
    """Format large counts such as shares or revenue in compact plain form."""
    num = _to_float(value)
    if num is None:
        return "N/A"
    return _format_compact(num)
