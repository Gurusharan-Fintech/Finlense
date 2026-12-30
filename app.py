"""FinLens AI Home: two doors for companies and concepts."""

import html

import streamlit as st

from core.niches import active_niches, days_since_refresh, days_until_refresh, refresh_cadence_days
from core.stocks import format_stock_label, search_stocks, stock_count, symbol_for_yahoo
from core.terms import get_term, search_terms, term_of_the_day
from core.videos import featured_videos
from ui.components import (
    nav_pages,
    render_chip,
    render_door_card,
    render_empty_state,
    render_footer,
    render_hero,
    render_nav,
    render_section_header,
    render_stat_card,
    render_term_card,
    render_video_card,
)
from ui.theme import inject_theme

st.set_page_config(
    page_title="FinLens AI",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)
inject_theme()


_POPULAR_SYMBOLS = ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA", "GOOGL", "META", "BRK.B")
_POPULAR_TERM_IDS = (
    "acct-ebitda",
    "cf-dcf",
    "mkt-beta",
    "acct-free-cash-flow",
    "pe-leveraged-buyout",
    "quant-sharpe-ratio",
)


def _company_matches(query: str, include_all: bool) -> list[dict]:
    if query:
        return search_stocks(query, include_all=include_all, limit=8)
    matches = []
    for symbol in _POPULAR_SYMBOLS:
        hits = search_stocks(symbol, include_all=False, limit=1)
        if hits:
            matches.append(hits[0])
    return matches


def _concept_matches(query: str) -> list[dict]:
    if query:
        return search_terms(query=query, limit=8)
    return [term for term in (get_term(term_id) for term_id in _POPULAR_TERM_IDS) if term]


def _render_company_door() -> None:
    render_door_card(
        "Door one",
        "Companies",
        "Search any S&P 500 or US-listed company and get the story behind the ticker.",
        "S&P 500 + all US stocks",
        accent="lime",
    )
    st.text_input(
        "Search a company",
        key="company_query",
        placeholder="Apple, AAPL, NVIDIA...",
    )
    include_all = st.checkbox(
        "Include all US stocks",
        key="include_all_us",
        value=False,
    )
    query = st.session_state.get("company_query", "").strip()
    count = stock_count(include_all=include_all)
    st.caption(f"Popular companies" if not query else f"Indexed {count} companies.")

    matches = _company_matches(query, include_all)
    if not matches:
        st.caption("No companies matched that search.")
        return

    for stock in matches:
        symbol = stock.get("symbol", "")
        if st.button(format_stock_label(stock), key=f"home_stock_{symbol}"):
            st.session_state["selected_ticker"] = symbol_for_yahoo(symbol)
            st.session_state["selected_company_name"] = stock.get("name", symbol)
            st.switch_page("pages/4_Professional_Dashboard.py")


def _render_concept_door() -> None:
    all_terms = search_terms()
    render_door_card(
        "Door two",
        "Concepts",
        "Look up any financial term in plain English, with a real example and a quick check.",
        f"{len(all_terms)} concepts indexed",
        accent="blue",
    )
    st.text_input(
        "Search a concept",
        key="concept_query",
        placeholder="P/E ratio, EBITDA, beta...",
    )
    query = st.session_state.get("concept_query", "").strip()
    st.caption("Popular concepts" if not query else f"Indexed {len(all_terms)} concepts.")

    matches = _concept_matches(query)
    if not matches:
        st.caption("No concepts matched that search.")
        return

    for term in matches:
        if st.button(term.get("term", ""), key=f"home_term_{term.get('id', '')}"):
            st.session_state["selected_term_id"] = term.get("id", "")
            st.switch_page("pages/3_Concepts.py")
        one_liner = html.escape(str(term.get("one_liner", "")))
        st.markdown(f'<p class="fl-quiet">{one_liner}</p>', unsafe_allow_html=True)


def _render_trending_shelf() -> None:
    render_section_header("This fortnight", "The current video niche and what is new.")
    niches = active_niches()
    niche = niches[0] if niches else None
    until = days_until_refresh()
    since = days_since_refresh()
    cadence = refresh_cadence_days()

    left, right = st.columns([3, 2])
    with left:
        if niche:
            st.markdown(
                '<div class="fl-card fl-card-shadow">'
                + render_chip(str(niche.get("name", "Current niche")), "lime")
                + f'<h3 class="fl-card-title">{html.escape(str(niche.get("name", "")))}</h3>'
                + f'<p class="fl-card-body">{html.escape(str(niche.get("description", "")))}</p>'
                + f'<p class="fl-quiet">{html.escape(str(niche.get("why_trending", "")))}</p>'
                + "</div>",
                unsafe_allow_html=True,
            )
        else:
            render_empty_state(
                "No active niche yet",
                "The fortnightly niche list will appear here once it is loaded.",
                phase="Phase 3",
            )
    with right:
        st.markdown(
            render_stat_card(
                "Next niche refresh",
                f"In {until} days",
                f"Last refreshed {since} days ago on a {cadence}-day cycle.",
            ),
            unsafe_allow_html=True,
        )

    import re
    from pathlib import Path

    videos = featured_videos(3)
    if videos:
        root = Path(__file__).resolve().parent
        cols = st.columns(min(3, len(videos)))
        for col, video in zip(cols, videos):
            with col:
                youtube_id = re.sub(r"[^A-Za-z0-9_-]", "", str(video.get("youtube_id", "")))
                local_raw = str(video.get("local_file") or "").strip()
                local_path = None
                if local_raw and not youtube_id:
                    candidate = Path(local_raw)
                    if not candidate.is_absolute():
                        candidate = root / candidate
                    if candidate.is_file():
                        local_path = candidate
                if youtube_id:
                    st.markdown(render_video_card(video), unsafe_allow_html=True)
                elif local_path is not None:
                    title = html.escape(
                        str(video.get("title") or video.get("target_label") or "New analogy video")
                    )
                    target = html.escape(str(video.get("target_label") or ""))
                    chips = render_chip(target, "lime") if target else ""
                    st.markdown(
                        '<div class="fl-video-card"><div class="fl-video-meta">'
                        f'<p class="fl-video-title">{title}</p>'
                        f"{chips}"
                        "</div></div>",
                        unsafe_allow_html=True,
                    )
                    st.video(str(local_path))
                else:
                    st.markdown(render_video_card(video), unsafe_allow_html=True)
    else:
        render_empty_state(
            "No videos yet",
            "Short analogy videos arrive in Phase 3. Start with a company or a concept above.",
            phase="Phase 3",
        )


def _render_term_of_the_day() -> None:
    render_section_header("Term of the day", "One idea to take away today.")
    term = term_of_the_day()
    if not term:
        render_empty_state(
            "No terms loaded yet",
            "The concepts library will show a daily term here once content is available.",
        )
        return
    st.markdown(render_term_card(term), unsafe_allow_html=True)
    if st.button(f"Open {term.get('term', 'term')}", key="home_term_of_day"):
        st.session_state["selected_term_id"] = term.get("id", "")
        st.switch_page("pages/3_Concepts.py")


def render_home() -> None:
    render_nav()
    render_hero("FinLens AI", "Translates Wall Street into a walk down your street.")

    company_col, concept_col = st.columns(2)
    with company_col:
        _render_company_door()
    with concept_col:
        _render_concept_door()

    _render_trending_shelf()
    _render_term_of_the_day()
    render_footer()


if __name__ == "__main__":
    pg = st.navigation(list(nav_pages().values()))
    pg.run()
