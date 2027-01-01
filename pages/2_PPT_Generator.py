"""PPT Generator: build and download a company deck or a concept deck."""

from __future__ import annotations

import html
import json
import re

import pandas as pd
import streamlit as st

from core.ai import deck_company_copy
from core.market import company_snapshot
from core.metrics import build_at_a_glance, valuation_note
from core.concept_ppt import build_concept_deck, concept_deck_outline
from core.ppt import build_company_deck, deck_outline
from core.stocks import format_stock_label, search_stocks, symbol_for_yahoo
from core.terms import get_term, search_terms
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
        # Revenue growth and debt are left out: the metrics above carry them with the right period and unit.
        "reported": {
            key: info.get(key)
            for key in (
                "trailingPE",
                "forwardPE",
                "priceToBook",
                "pegRatio",
                "totalRevenue",
                "profitMargins",
                "netIncomeToCommon",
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


def _render_outline(titles=None, subtitle="Eight slides built from the same facts as the dashboard.") -> None:
    render_section_header("Deck outline", subtitle)
    rows = []
    for idx, title in enumerate(titles if titles is not None else deck_outline(), start=1):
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


def _render_concept_picker() -> dict | None:
    selected = _safe(st.session_state.get("selected_term_id"))
    if selected:
        term = get_term(selected)
        if term is None:
            st.session_state["selected_term_id"] = ""
            st.rerun()
            return None
        label = f"{term.get('term', selected)} ({term.get('category', '')})"
        st.markdown("<div>" + render_chip(label, "lime") + "</div>", unsafe_allow_html=True)
        if st.button("Pick a different concept", key="ppt_change_concept"):
            st.session_state["selected_term_id"] = ""
            st.rerun()
        return term

    query = st.text_input(
        "Search a concept",
        key="ppt_concept_query",
        placeholder="DCF, EBITDA, beta...",
    )
    text = query.strip()
    matches = search_terms(query=text, limit=10)
    if matches:
        for term in matches:
            label = f"{term.get('term', '')} - {term.get('category', '')}"
            if st.button(label, key=f"ppt_term_{term.get('id', '')}"):
                st.session_state["selected_term_id"] = term.get("id", "")
                st.rerun()
    elif text:
        st.caption("No concepts matched that search.")
    return None


def _render_company_mode() -> None:
    render_section_header("Pick a company", "Use your current selection or search the stock index.")
    ticker = _render_picker()
    _render_outline()

    if not ticker:
        render_empty_state(
            "Choose a company to start",
            "Search above or pick a company on Home, then generate the deck.",
            phase="Companies",
        )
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


def _render_concept_mode() -> None:
    render_section_header("Pick a concept", "Use your selection from Concepts or search the library.")
    term = _render_concept_picker()
    _render_outline(
        titles=concept_deck_outline(),
        subtitle="Six slides built from the term's plain-English definition, example, and quiz.",
    )

    if term is None:
        render_empty_state(
            "Choose a concept to start",
            "Search above or pick a term on the Concepts page, then generate the deck.",
            phase="Concepts",
        )
        return

    term_id = str(term.get("id", ""))
    if st.button("Generate concept PPT", key="ppt_generate_concept", type="primary"):
        with st.spinner(f"Building the {term.get('term', term_id)} deck..."):
            try:
                deck_bytes = build_concept_deck(term).getvalue()
                cache = st.session_state.get("ppt_concept_decks")
                if not isinstance(cache, dict):
                    cache = {}
                cache[term_id] = deck_bytes
                st.session_state["ppt_concept_decks"] = cache
            except Exception:
                st.error("Could not build the concept deck. Try another term.")

    cache = st.session_state.get("ppt_concept_decks")
    deck_bytes = cache.get(term_id) if isinstance(cache, dict) else None
    if deck_bytes:
        st.download_button(
            "Download .pptx",
            data=deck_bytes,
            file_name=f"{term_id}_FinLens_concept.pptx",
            mime=_PPT_MIME,
            key=f"ppt_concept_download_{term_id}",
        )
        st.caption("Six slides: definition, how it works, example, formula, pitfalls, and a quick check.")
    else:
        st.caption("Click Generate concept PPT to build the file.")


def main() -> None:
    render_nav()
    render_hero(
        "PPT Generator",
        "Clean company or concept decks, ready to download as a .pptx file.",
    )

    default_mode = "Concept" if st.session_state.get("selected_term_id") else "Company"
    mode = st.session_state.get("ppt_mode", default_mode)
    mode_cols = st.columns(2)
    with mode_cols[0]:
        if st.button(
            "Company",
            type="primary" if mode == "Company" else "secondary",
            key="ppt_mode_company",
            use_container_width=True,
        ):
            st.session_state["ppt_mode"] = "Company"
            st.rerun()
    with mode_cols[1]:
        if st.button(
            "Concept",
            type="primary" if mode == "Concept" else "secondary",
            key="ppt_mode_concept",
            use_container_width=True,
        ):
            st.session_state["ppt_mode"] = "Concept"
            st.rerun()
    st.caption(
        "Company decks cover eight slides. Concept decks cover six slides."
    )

    if mode == "Concept":
        _render_concept_mode()
    else:
        _render_company_mode()

    render_footer()


if __name__ == "__main__":
    main()
