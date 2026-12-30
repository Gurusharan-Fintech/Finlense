"""Concepts library: browse, search, and read financial terms in plain English."""

import html

import streamlit as st

from core.terms import (
    CATEGORIES,
    DIFFICULTIES,
    SUBCATEGORIES,
    category_counts,
    get_term,
    search_terms,
)
from ui.components import (
    render_chip,
    render_empty_state,
    render_footer,
    render_hero,
    render_nav,
    render_section_header,
    render_stat_card,
    render_term_card,
)
from ui.theme import inject_theme

inject_theme()


def _text(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _render_term_detail(term: dict) -> None:
    if st.button("All concepts", key="concepts_back"):
        st.session_state["selected_term_id"] = ""
        st.rerun()

    render_hero(str(term.get("term", "")), str(term.get("one_liner", "")))
    chips = ""
    if term.get("category"):
        chips += render_chip(str(term["category"]), "lime")
    if term.get("subcategory"):
        chips += render_chip(str(term["subcategory"]), "paper")
    if term.get("difficulty"):
        chips += render_chip(str(term["difficulty"]), "ink")
    quiz = term.get("quiz") or []
    chips += render_chip(f"{len(quiz)} quiz questions", "blue")
    st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)

    render_section_header("Plain explanation")
    st.markdown(_text(term.get("explanation", "")))

    if term.get("example"):
        render_section_header("A real example")
        st.markdown(_text(term["example"]))

    if term.get("formula"):
        render_section_header("The formula")
        st.markdown(
            f'<div class="fl-note fl-note-mono">{_text(term["formula"])}</div>',
            unsafe_allow_html=True,
        )

    if term.get("common_mistake"):
        render_section_header("Common mistake")
        st.markdown(_text(term["common_mistake"]))

    render_section_header("What comes next")
    quiz_cols = st.columns(3)
    with quiz_cols[0]:
        st.button("Watch analogy video (coming later)", disabled=True, key="soon_video")
    with quiz_cols[1]:
        st.button("Get PPT (coming later)", disabled=True, key="soon_ppt")
    with quiz_cols[2]:
        st.button("Take quiz (coming later)", disabled=True, key="soon_quiz")
    st.markdown(
        render_stat_card(
            "Practice questions",
            str(len(quiz)),
            "Short checks for this term arrive with the quiz in Phase 2.",
        ),
        unsafe_allow_html=True,
    )

    related = term.get("related") or []
    related_terms = [get_term(str(rid)) for rid in related]
    related_terms = [item for item in related_terms if item]
    if related_terms:
        render_section_header("Related concepts")
        rel_cols = st.columns(min(len(related_terms), 3))
        for col, item in zip(rel_cols, related_terms):
            with col:
                if st.button(str(item.get("term", "")), key=f"related_{item.get('id', '')}"):
                    st.session_state["selected_term_id"] = item.get("id", "")
                    st.rerun()

    sources = term.get("sources") or []
    if sources:
        st.markdown(
            f'<p class="fl-quiet">Sources: {_text(", ".join(str(s) for s in sources))}</p>',
            unsafe_allow_html=True,
        )


def _render_browse() -> None:
    counts = category_counts()
    selected_category = st.session_state.get("concept_category", "All")
    if selected_category not in CATEGORIES:
        selected_category = "All"

    category_options = ["All"] + list(CATEGORIES)
    for row_start in range(0, len(category_options), 5):
        row = category_options[row_start : row_start + 5]
        cols = st.columns(len(row))
        for col, cat in zip(cols, row):
            with col:
                count = sum(counts.values()) if cat == "All" else counts.get(cat, 0)
                is_active = selected_category == cat
                label = f"All ({count})" if cat == "All" else f"{cat} ({count})"
                if st.button(
                    label,
                    key=f"concept_cat_{cat}",
                    type="primary" if is_active else "secondary",
                ):
                    st.session_state["concept_category"] = cat
                    st.session_state["concept_subcategory"] = "All"
                    st.rerun()

    category = None if selected_category == "All" else selected_category
    subcats = SUBCATEGORIES.get(selected_category, []) if category else []
    if subcats:
        st.selectbox("Subcategory", ["All"] + list(subcats), key="concept_subcategory")
        subcategory = st.session_state.get("concept_subcategory", "All")
        subcategory = None if subcategory == "All" else subcategory
    else:
        st.session_state["concept_subcategory"] = "All"
        subcategory = None

    st.radio(
        "Difficulty",
        ["All"] + list(DIFFICULTIES),
        horizontal=True,
        key="concept_difficulty",
    )
    difficulty = st.session_state.get("concept_difficulty", "All")
    difficulty = None if difficulty == "All" else difficulty

    st.text_input(
        "Search concepts",
        key="concept_query",
        placeholder="Try P/E ratio, EBITDA, beta...",
    )
    query = st.session_state.get("concept_query", "").strip()
    results = search_terms(
        query=query,
        category=category,
        difficulty=difficulty,
        subcategory=subcategory,
    )
    st.caption(f"{len(results)} concepts")

    if not results:
        render_empty_state(
            "No concepts matched",
            "Try a different search or clear the category and difficulty filters.",
        )
        return

    for row_start in range(0, len(results), 2):
        pair = results[row_start : row_start + 2]
        cols = st.columns(len(pair))
        for col, term in zip(cols, pair):
            with col:
                st.markdown(render_term_card(term), unsafe_allow_html=True)
                if st.button("Open concept", key=f"open_term_{term.get('id', '')}"):
                    st.session_state["selected_term_id"] = term.get("id", "")
                    st.rerun()


def main() -> None:
    render_nav()

    selected_id = st.session_state.get("selected_term_id", "")
    if selected_id:
        term = get_term(str(selected_id))
        if term is None:
            st.session_state["selected_term_id"] = ""
            st.rerun()
        else:
            _render_term_detail(term)
            render_section_header("Browse concepts", "Search the full library.")
            _render_browse()
            render_footer()
            return

    render_hero("Concepts", "Every financial term, explained in plain English.")
    st.markdown(
        '<div class="fl-note">'
        "Pick a category or search for a term. Each page gives you the plain meaning, "
        "a worked example, the common mistake, and a quick check."
        "</div>",
        unsafe_allow_html=True,
    )
    render_section_header("Browse concepts", "Filter by category, subcategory, or difficulty.")
    _render_browse()
    render_footer()


if __name__ == "__main__":
    main()
