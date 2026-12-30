"""PPT Generator (Phase 1 and 2 placeholder)."""

import html

import streamlit as st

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


def main() -> None:
    render_nav()
    render_hero(
        "PPT Generator",
        "A clean slide deck for a company or a concept, ready to download.",
    )
    st.markdown(
        '<div class="fl-note">'
        "Company decks cover what the business does, the numbers, valuation, risks, and the takeaway. "
        "Concept decks cover the definition, how it works, a worked example, and common pitfalls."
        "</div>",
        unsafe_allow_html=True,
    )

    ticker = st.session_state.get("selected_ticker", "")
    term_id = st.session_state.get("selected_term_id", "")
    company_name = st.session_state.get("selected_company_name", "")

    render_section_header("Current selection", "Decks will use whatever you pick on Home.")
    chips = ""
    if ticker:
        label = f"{ticker} · {company_name}" if company_name else str(ticker)
        chips += render_chip(label, "lime")
    if term_id:
        chips += render_chip(f"Concept {term_id}", "blue")
    if chips:
        st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)
    else:
        st.markdown(
            '<p class="fl-quiet">'
            + html.escape("No company or concept picked yet. Start on Home to choose one.")
            + "</p>",
            unsafe_allow_html=True,
        )

    render_empty_state(
        "Deck downloads are coming next",
        "The .pptx builder ships with Phase 1 for companies and Phase 2 for concepts. "
        "Search on Home to explore what will feed into those decks.",
        phase="Phase 1 and 2",
    )
    render_footer()


if __name__ == "__main__":
    main()
