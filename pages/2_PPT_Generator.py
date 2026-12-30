"""PPT Generator: build and download an 8-slide company deck."""

from __future__ import annotations

import html
import json
import re

import pandas as pd
import streamlit as st

from core.ai import deck_company_copy
from core.market import company_snapshot
from core.metrics import build_at_a_glance, valuation_note
from core.ppt import build_company_deck, deck_outline
from core.stocks import format_stock_label, search_stocks, symbol_for_yahoo
from ui.components import (
    render_chip,
    render_empty_state,
    render_footer,
    render_hero,
    render_nav,
    render_section_header,
)
from ui.theme import inject_theme

inject_theme()

_PPT_MIME = "application/vnd.openxmlformats-officedocument.presentationml.presentation"


def _safe(value, default=""):
    if value is None:
        return default
    try:
        if isinstance(value, float) and value != value:
            return default
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return text if text and text.lower() not in ("nan", "none") else default


def _facts_json(ticker: str, snapshot: dict, metrics: list[dict]) -> str:
    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    facts = {
        "ticker": ticker,
        "name": _safe(snapshot.get("name"), ticker),
        "sector": _safe(snapshot.get("sector")),
        "industry": _safe(snapshot.get("industry")),
        "summary": _safe(snapshot.get("summary")),
        "price": _safe(snapshot.get("price"), "N/A"),
        "change_pct": _safe(snapshot.get("change_pct"), "N/A"),
        "market_cap": _safe(snapshot.get("market_cap"), "N/A"),
        "valuation_note": valuation_note(info),
        "metrics": [
            {"label": _safe(m.get("label")), "value": _safe(m.get("value")), "hint": _safe(m.get("hint"))}
            for m in metrics
            if isinstance(m, dict)
        ],
        "reported": {
            key: info.get(key)
            for key in (
                "trailingPE",
                "forwardPE",
                "priceToBook",
                "pegRatio",
                "totalRevenue",
                "revenueGrowth",
                "profitMargins",
                "netIncomeToCommon",
                "debtToEquity",
                "dividendYield",
                "beta",
            )
            if key in info
        },
    }
    return json.dumps(facts, sort_keys=True, default=str)


def _build_deck_bytes(ticker: str) -> tuple[bytes, bool]:
    """Return (pptx bytes, used_ai_copy). Falls back to rule-based copy on any error."""
    snapshot = company_snapshot(ticker) or {}
    history = snapshot.get("history") if isinstance(snapshot.get("history"), pd.DataFrame) else pd.DataFrame()
    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    metrics = build_at_a_glance(info, history)
    if not isinstance(metrics, list):
        metrics = []
    copy = {}
    try:
        copy = deck_company_copy(ticker, _facts_json(ticker, snapshot, metrics)) or {}
    except Exception:
        copy = {}
    if not isinstance(copy, dict):
        copy = {}
    deck = build_company_deck(ticker, snapshot, metrics, copy)
    return deck.getvalue(), bool(copy)


def _render_outline() -> None:
    render_section_header("Deck outline", "Eight slides built from the same facts as the dashboard.")
    rows = []
    for idx, title in enumerate(deck_outline(), start=1):
        rows.append(
            '<div class="fl-stat" style="display:flex;align-items:center;gap:0.75rem;margin-bottom:0.55rem;">'
            + render_chip(f"{idx:02d}", "lime" if idx % 2 else "ink")
            + f'<span style="font-weight:740;font-size:1.02rem;">{html.escape(title)}</span>'
            + "</div>"
        )
    st.markdown("".join(rows), unsafe_allow_html=True)


def _render_picker() -> str:
    selected = _safe(st.session_state.get("selected_ticker"))
    if selected:
        name = _safe(st.session_state.get("selected_company_name"))
        label = f"{selected} - {name}" if name else selected
        st.markdown("<div>" + render_chip(label, "lime") + "</div>", unsafe_allow_html=True)
        if st.button("Pick a different company", key="ppt_change_company"):
            st.session_state["selected_ticker"] = ""
            st.session_state["selected_company_name"] = ""
            st.rerun()
        return selected

    query = st.text_input(
        "Search a company",
        key="ppt_company_query",
        placeholder="Apple, AAPL, NVIDIA...",
    )
    include_all = st.checkbox("Include all US stocks", key="ppt_include_all", value=False)
    text = query.strip()
    matches = search_stocks(text, include_all=include_all, limit=8)
    if matches:
        for stock in matches:
            symbol = stock.get("symbol", "")
            if st.button(format_stock_label(stock), key=f"ppt_stock_{symbol}"):
                st.session_state["selected_ticker"] = symbol_for_yahoo(symbol)
                st.session_state["selected_company_name"] = stock.get("name", symbol)
                st.rerun()
    elif text:
        st.caption("No companies matched that search.")
        if re.fullmatch(r"[A-Za-z0-9.\-]{1,8}", text):
            ticker = symbol_for_yahoo(text.upper())
            if st.button(f"Use ticker {ticker}", key="ppt_direct_ticker"):
                st.session_state["selected_ticker"] = ticker
                st.session_state["selected_company_name"] = ""
                st.rerun()
    return ""


def main() -> None:
    render_nav()
    render_hero(
        "PPT Generator",
        "A clean company deck in eight slides, ready to download as a .pptx file.",
    )

    mode_cols = st.columns(2)
    with mode_cols[0]:
        st.button("Company", type="primary", key="ppt_mode_company", use_container_width=True)
    with mode_cols[1]:
        st.button("Concept - Coming in Phase 2", disabled=True, key="ppt_mode_concept", use_container_width=True)
    st.caption("Company decks are live. Concept decks arrive in Phase 2.")

    render_section_header("Pick a company", "Use your current selection or search the stock index.")
    ticker = _render_picker()
    _render_outline()

    if not ticker:
        render_empty_state(
            "Choose a company to start",
            "Search above or pick a company on Home, then generate the deck.",
            phase="Companies",
        )
        render_footer()
        return

    if st.button("Generate PPT", key="ppt_generate", type="primary"):
        with st.spinner(f"Building the {ticker} deck..."):
            try:
                deck_bytes, used_ai = _build_deck_bytes(ticker)
                cache = st.session_state.get("ppt_decks")
                if not isinstance(cache, dict):
                    cache = {}
                cache[ticker] = deck_bytes
                st.session_state["ppt_decks"] = cache
                st.session_state["ppt_deck_ai_copy"] = used_ai
            except Exception:
                st.error("Could not build the deck. Yahoo Finance may be unavailable right now.")

    cache = st.session_state.get("ppt_decks")
    deck_bytes = cache.get(ticker) if isinstance(cache, dict) else None
    if deck_bytes:
        st.download_button(
            "Download .pptx",
            data=deck_bytes,
            file_name=f"{ticker}_FinLens_deck.pptx",
            mime=_PPT_MIME,
            key=f"ppt_download_{ticker}",
        )
        if st.session_state.get("ppt_deck_ai_copy"):
            st.caption("Slide copy uses AI text grounded in Yahoo Finance facts.")
        else:
            st.caption("Slide copy is rule-based from Yahoo Finance figures. No AI summary was used.")
    else:
        st.caption("Click Generate PPT to build the file.")

    render_footer()


if __name__ == "__main__":
    main()
