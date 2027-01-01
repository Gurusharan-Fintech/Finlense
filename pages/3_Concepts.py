"""Concepts library: browse, search, read terms, and practise with quizzes."""

from __future__ import annotations

import html

import streamlit as st

from core.quiz import (
    available_question_count,
    quiz_summary,
    score_answer,
    start_quiz,
)
from core.terms import (
    CATEGORIES,
    DIFFICULTIES,
    SUBCATEGORIES,
    category_counts,
    get_term,
    load_terms,
    search_terms,
)
from core.videos import load_videos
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

_QUIZ_MODES = ("Per term", "Per category", "Mixed")
_MODE_KEYS = {"Per term": "term", "Per category": "category", "Mixed": "mixed"}


def _text(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _render_quiz_card(
    question: str,
    feedback: str = "",
    is_correct: bool | None = None,
    explanation: str = "",
) -> str:
    """Local quiz card so this page does not depend on new symbols in ui.components."""
    feedback_html = ""
    if is_correct is not None:
        bg = "#C7FF3D" if is_correct else "#FFFFFF"
        tag = "Correct" if is_correct else "Not quite"
        tag_bg = "#111111" if is_correct else "#2B4EFF"
        explanation_html = (
            f'<p style="margin:0;line-height:1.5;font-size:0.94rem;">{_text(explanation)}</p>'
            if explanation else ""
        )
        feedback_html = (
            f'<div style="margin-top:1rem;background:{bg};border:2px solid #111111;'
            'border-radius:14px;padding:0.8rem 1rem;">'
            f'<span style="display:inline-block;background:{tag_bg};color:#FFFFFF;'
            'border:2px solid #111111;border-radius:999px;padding:0.15rem 0.65rem;'
            f'font-size:0.78rem;font-weight:700;margin-right:0.6rem;">{_text(tag)}</span>'
            f'<strong style="font-size:0.98rem;">{_text(feedback)}</strong>'
            f'<div style="margin-top:0.55rem;">{explanation_html}</div>'
            "</div>"
        )
    return (
        '<article style="background:#FFFFFF;border:3px solid #111111;border-radius:18px;'
        'box-shadow:5px 5px 0 #111111;padding:1.1rem 1.25rem;margin:0.8rem 0 1.1rem 0;">'
        '<p style="margin:0 0 0.45rem 0;font-size:0.78rem;font-weight:700;'
        'color:#5A5A55;font-family:monospace;letter-spacing:0.04em;">QUICK CHECK</p>'
        f'<h3 style="margin:0;font-size:1.3rem;font-weight:780;line-height:1.28;">{_text(question)}</h3>'
        f"{feedback_html}"
        "</article>"
    )


def _begin_quiz(mode: str, scope: str = "", limit: int = 5) -> bool:
    """Start a quiz and store its state under st.session_state['quiz_*']."""
    questions = start_quiz(mode, scope, limit)
    if not questions:
        return False
    st.session_state["quiz_questions"] = questions
    st.session_state["quiz_mode"] = mode
    st.session_state["quiz_scope"] = scope
    st.session_state["quiz_limit"] = int(limit)
    st.session_state["quiz_index"] = 0
    st.session_state["quiz_answered"] = False
    st.session_state["quiz_selected"] = None
    st.session_state["quiz_results"] = []
    st.session_state["quiz_last_correct"] = None
    st.session_state["quiz_last_explanation"] = ""
    st.session_state["quiz_active"] = True
    st.session_state["quiz_finished"] = False
    return True


def _render_quiz_setup() -> None:
    render_hero("Quiz", "Test what you know, one question at a time.")
    st.markdown(
        '<div class="fl-note">'
        "Pick a term, a category, or mix everything together. "
        "Every answer shows a short explanation before you move on."
        "</div>",
        unsafe_allow_html=True,
    )

    terms = load_terms()
    term_labels = {
        str(t.get("id", "")): f"{t.get('term', '')} ({t.get('category', '')})"
        for t in terms
        if t.get("id")
    }
    term_ids = sorted(term_labels, key=lambda tid: term_labels[tid].lower())

    quiz_mode = st.selectbox("Quiz mode", list(_QUIZ_MODES), key="quiz_mode_select")
    mode_key = _MODE_KEYS.get(quiz_mode, "term")

    scope = ""
    if mode_key == "term":
        if not term_ids:
            render_empty_state("No terms yet", "The concepts library is empty right now.")
            return
        scope = st.selectbox(
            "Choose a term",
            term_ids,
            format_func=lambda tid: term_labels.get(tid, tid),
            key="quiz_term_scope",
        )
    elif mode_key == "category":
        scope = st.selectbox("Choose a category", list(CATEGORIES), key="quiz_category_scope")

    if mode_key == "term":
        st.caption("A per-term quiz uses all 3 questions for that term.")
    else:
        st.selectbox("Number of questions", [3, 5, 10], index=1, key="quiz_limit_select")
    limit = 3 if mode_key == "term" else int(st.session_state.get("quiz_limit_select", 5))

    count = available_question_count(mode_key, scope)
    render_section_header("Ready when you are", f"{count} questions available for this choice.")
    if st.button("Start quiz", key="quiz_start", type="primary"):
        if _begin_quiz(mode_key, scope, limit):
            st.rerun()
        else:
            st.error("No quiz questions are available for that choice.")


def _render_active_quiz() -> None:
    questions = st.session_state.get("quiz_questions") or []
    idx = int(st.session_state.get("quiz_index", 0))
    if not questions or idx >= len(questions):
        st.session_state["quiz_active"] = False
        st.session_state["quiz_finished"] = True
        st.rerun()
        return

    question = questions[idx]
    answered = bool(st.session_state.get("quiz_answered", False))
    chips = (
        render_chip(str(question.get("term", "")), "lime")
        + render_chip(str(question.get("category", "")), "paper")
        + render_chip(f"Question {idx + 1} of {len(questions)}", "blue")
    )
    st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)

    correct = st.session_state.get("quiz_last_correct") if answered else None
    feedback = ("Correct." if correct else "Not quite.") if answered else ""
    explanation = st.session_state.get("quiz_last_explanation", "") if answered else ""
    st.markdown(
        _render_quiz_card(
            str(question.get("question", "")),
            feedback=feedback,
            is_correct=correct,
            explanation=explanation,
        ),
        unsafe_allow_html=True,
    )

    for opt_idx, option in enumerate(question.get("options") or []):
        label = f"{chr(65 + opt_idx)}. {option}"
        if st.button(
            label,
            key=f"quiz_option_{idx}_{opt_idx}",
            disabled=answered,
            use_container_width=True,
        ):
            is_correct, why = score_answer(question, opt_idx)
            results = list(st.session_state.get("quiz_results") or [])
            results.append({
                "correct": is_correct,
                "selected": opt_idx,
                "answer": question.get("answer"),
                "term_id": question.get("term_id", ""),
                "question": question.get("question", ""),
            })
            st.session_state["quiz_results"] = results
            st.session_state["quiz_selected"] = opt_idx
            st.session_state["quiz_answered"] = True
            st.session_state["quiz_last_correct"] = is_correct
            st.session_state["quiz_last_explanation"] = why
            st.rerun()

    if answered:
        if st.button("Next", key="quiz_next", type="primary"):
            if idx + 1 < len(questions):
                st.session_state["quiz_index"] = idx + 1
                st.session_state["quiz_answered"] = False
                st.session_state["quiz_selected"] = None
                st.session_state["quiz_last_correct"] = None
                st.session_state["quiz_last_explanation"] = ""
                st.rerun()
            else:
                st.session_state["quiz_active"] = False
                st.session_state["quiz_finished"] = True
                st.rerun()

    if st.button("Exit quiz", key="quiz_exit"):
        st.session_state["quiz_active"] = False
        st.session_state["quiz_finished"] = False
        st.session_state["quiz_results"] = []
        st.rerun()


def _render_quiz_summary() -> None:
    summary = quiz_summary(st.session_state.get("quiz_results") or [])
    render_hero("Quiz complete", "See how you did, then try again whenever you like.")
    st.markdown(
        render_stat_card(
            "Your score",
            f"{summary['correct']} of {summary['total']}",
            f"{summary['pct']}% correct",
        ),
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="fl-note">{_text(summary["message"])}</div>',
        unsafe_allow_html=True,
    )

    results = [r for r in (st.session_state.get("quiz_results") or []) if isinstance(r, dict)]
    if results:
        render_section_header("Question review")
        for idx, row in enumerate(results, start=1):
            mark = "Correct" if row.get("correct") else "Not quite"
            tone = "lime" if row.get("correct") else "blue"
            st.markdown(
                "<div>"
                + render_chip(f"{idx:02d}  {mark}", tone)
                + f'<span style="font-weight:640;">{_text(row.get("question", ""))}</span>'
                + "</div>",
                unsafe_allow_html=True,
            )

    render_section_header("Keep going")
    action_cols = st.columns(2)
    with action_cols[0]:
        if st.button("Retry", key="quiz_retry", type="primary"):
            seed = int(st.session_state.get("quiz_seed") or 0) + 1
            st.session_state["quiz_seed"] = seed
            _begin_quiz(
                str(st.session_state.get("quiz_mode") or "mixed"),
                str(st.session_state.get("quiz_scope") or ""),
                int(st.session_state.get("quiz_limit") or 5),
            )
            st.rerun()
    with action_cols[1]:
        if st.button("Back to quiz setup", key="quiz_setup_back"):
            st.session_state["quiz_finished"] = False
            st.session_state["quiz_results"] = []
            st.rerun()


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
    video = next(
        (v for v in load_videos() if v.get("target_type") == "concept" and v.get("target_id") == term.get("id")),
        None,
    )
    quiz_cols = st.columns(3)
    if video:
        with quiz_cols[2]:
            if st.button("Watch analogy video", key="term_watch_video"):
                st.session_state["analogy_pending"] = {
                    "target_type": "Concept",
                    "target_id": video["target_id"],
                    "niche_id": video.get("niche_id", ""),
                }
                st.switch_page("pages/1_Analogies.py")
    with quiz_cols[0]:
        if st.button("Get PPT", key="term_get_ppt"):
            st.session_state["selected_term_id"] = str(term.get("id", ""))
            st.session_state["ppt_mode"] = "Concept"
            st.switch_page("pages/2_PPT_Generator.py")
    with quiz_cols[1]:
        if st.button("Take quiz for this term", key="term_take_quiz"):
            st.session_state["quiz_pending_term_id"] = str(term.get("id", ""))
            st.session_state["selected_term_id"] = ""
            st.rerun()
    st.markdown(
        render_stat_card(
            "Practice questions",
            str(len(quiz)),
            "Short checks for this term are live in Quiz mode.",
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
    pending_term = st.session_state.get("quiz_pending_term_id", "")
    if pending_term:
        del st.session_state["quiz_pending_term_id"]
        st.session_state["concepts_mode"] = "Quiz"
        st.session_state["quiz_mode_select"] = "Per term"
        st.session_state["quiz_term_scope"] = str(pending_term)
        _begin_quiz("term", str(pending_term), 3)

    render_nav()
    st.radio("Mode", ["Library", "Quiz"], horizontal=True, key="concepts_mode")
    mode = st.session_state.get("concepts_mode", "Library")

    if mode == "Quiz":
        if st.session_state.get("quiz_active"):
            _render_active_quiz()
        elif st.session_state.get("quiz_finished"):
            _render_quiz_summary()
        else:
            _render_quiz_setup()
        render_footer()
        return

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
