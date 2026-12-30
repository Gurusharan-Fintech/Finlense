"""Reusable HTML components for FinLens AI.

Every dynamic text value is HTML-escaped before rendering.
"""

import html
import re
from pathlib import Path

import streamlit as st

_ROOT = Path(__file__).resolve().parent.parent


_CHIP_TONES = {"ink", "lime", "blue", "paper"}
_NAV_ITEMS = (
    ("home", "Home"),
    ("analogies", "Analogies"),
    ("ppt", "PPT Generator"),
    ("concepts", "Concepts"),
    ("dashboard", "Dashboard"),
)


def _home_page_body() -> None:
    """Render Home without re-running app.py's navigation setup."""
    import app

    app.render_home()


def nav_pages() -> dict:
    """Return the five FinLens navigation pages, safe to call from any page."""
    return {
        "home": st.Page(_home_page_body, title="Home"),
        "analogies": st.Page(str(_ROOT / "pages/1_Analogies.py"), title="Analogies"),
        "ppt": st.Page(str(_ROOT / "pages/2_PPT_Generator.py"), title="PPT Generator"),
        "concepts": st.Page(str(_ROOT / "pages/3_Concepts.py"), title="Concepts"),
        "dashboard": st.Page(str(_ROOT / "pages/4_Professional_Dashboard.py"), title="Professional Dashboard"),
    }


def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def render_hero(title: str, subtitle: str) -> None:
    st.markdown(
        f'<section class="fl-hero">'
        f'<h1 class="fl-title">{_esc(title)}</h1>'
        f'<p class="fl-subtitle">{_esc(subtitle)}</p>'
        f"</section>",
        unsafe_allow_html=True,
    )


def render_section_header(title: str, subtitle: str = "") -> None:
    sub = f'<p class="fl-section-subtitle">{_esc(subtitle)}</p>' if subtitle else ""
    st.markdown(
        f'<div class="fl-section">'
        f'<h2 class="fl-section-title">{_esc(title)}</h2>'
        f"{sub}"
        f"</div>",
        unsafe_allow_html=True,
    )


def render_door_card(
    kicker: str,
    title: str,
    description: str,
    badge: str,
    accent: str = "lime",
) -> None:
    tone = "fl-door-blue" if accent == "blue" else "fl-door-lime"
    st.markdown(
        f'<section class="fl-door {tone}">'
        f'<span class="fl-kicker">{_esc(kicker)}</span>'
        f'<h2 class="fl-door-title">{_esc(title)}</h2>'
        f'<p class="fl-door-description">{_esc(description)}</p>'
        f'<div style="margin-top:1rem;"><span class="fl-tag">{_esc(badge)}</span></div>'
        f"</section>",
        unsafe_allow_html=True,
    )


def render_chip(label: str, tone: str = "ink") -> str:
    safe_tone = tone if tone in _CHIP_TONES else "ink"
    return f'<span class="fl-chip fl-chip-{safe_tone}">{_esc(label)}</span>'


def render_video_card(video: dict) -> str:
    video = video or {}
    youtube_id = re.sub(r"[^A-Za-z0-9_-]", "", str(video.get("youtube_id", "")))
    title = _esc(video.get("title") or video.get("target_label") or "New analogy video")
    target = _esc(video.get("target_label") or "")
    created = _esc(video.get("created_at") or "")

    if youtube_id:
        frame = (
            f'<div class="fl-video-frame">'
            f'<iframe src="https://www.youtube-nocookie.com/embed/{youtube_id}" '
            f'title="{title}" allow="accelerometer; encrypted-media; picture-in-picture" '
            f"allowfullscreen></iframe>"
            f"</div>"
        )
    else:
        frame = (
            '<div class="fl-video-frame"><div class="fl-video-placeholder">'
            '<span class="fl-chip fl-chip-ink">Coming in Phase 3</span>'
            f'<p class="fl-video-placeholder-title">{title}</p>'
            '<p class="fl-video-placeholder-note">Short analogy video not published yet.</p>'
            "</div></div>"
        )

    chips = render_chip(target, "lime") if target else ""
    date_text = f'<p class="fl-video-date">{created}</p>' if created else ""
    return (
        f'<article class="fl-video-card">{frame}'
        f'<div class="fl-video-meta"><p class="fl-video-title">{title}</p>'
        f"{chips}{date_text}</div></article>"
    )


def render_term_card(term: dict) -> str:
    term = term or {}
    category = _esc(term.get("category") or "")
    difficulty = _esc(term.get("difficulty") or "")
    name = _esc(term.get("term") or "")
    one_liner = _esc(term.get("one_liner") or "")

    chips = ""
    if category:
        chips += render_chip(category, "lime")
    if difficulty:
        chips += render_chip(difficulty, "paper")
    return (
        '<article class="fl-term-card">'
        f"<div>{chips}</div>"
        f'<h3 class="fl-term-name">{name}</h3>'
        f'<p class="fl-term-oneliner">{one_liner}</p>'
        "</article>"
    )


def render_quiz_card(
    question: str,
    feedback: str = "",
    is_correct: bool | None = None,
    explanation: str = "",
) -> str:
    """Return a chunky FinLens card for a quiz question and its feedback."""
    feedback_html = ""
    if is_correct is not None:
        bg = "#C7FF3D" if is_correct else "#FFFFFF"
        tag = "Correct" if is_correct else "Not quite"
        tag_bg = "#111111" if is_correct else "#2B4EFF"
        tag_color = "#FFFFFF"
        explanation_html = (
            f'<p style="margin:0;line-height:1.5;font-size:0.94rem;">{_esc(explanation)}</p>'
            if explanation else ""
        )
        feedback_html = (
            f'<div style="margin-top:1rem;background:{bg};border:2px solid #111111;'
            'border-radius:14px;padding:0.8rem 1rem;">'
            f'<span style="display:inline-block;background:{tag_bg};color:{tag_color};'
            'border:2px solid #111111;border-radius:999px;padding:0.15rem 0.65rem;'
            f'font-size:0.78rem;font-weight:700;margin-right:0.6rem;">{_esc(tag)}</span>'
            f'<strong style="font-size:0.98rem;">{_esc(feedback)}</strong>'
            f'<div style="margin-top:0.55rem;">{explanation_html}</div>'
            "</div>"
        )
    return (
        '<article style="background:#FFFFFF;border:3px solid #111111;border-radius:18px;'
        'box-shadow:5px 5px 0 #111111;padding:1.1rem 1.25rem;margin:0.8rem 0 1.1rem 0;">'
        '<p style="margin:0 0 0.45rem 0;font-size:0.78rem;font-weight:700;'
        'color:#5A5A55;font-family:monospace;letter-spacing:0.04em;">QUICK CHECK</p>'
        f'<h3 style="margin:0;font-size:1.3rem;font-weight:780;line-height:1.28;">{_esc(question)}</h3>'
        f"{feedback_html}"
        "</article>"
    )


def render_stat_card(label: str, value: str, hint: str = "") -> str:
    hint_html = f'<p class="fl-stat-hint">{_esc(hint)}</p>' if hint else ""
    return (
        '<div class="fl-stat">'
        f'<p class="fl-stat-label">{_esc(label)}</p>'
        f'<p class="fl-stat-value">{_esc(value)}</p>'
        f"{hint_html}"
        "</div>"
    )


def render_empty_state(title: str, message: str, phase: str = "") -> None:
    phase_html = f'<span class="fl-kicker">{_esc(phase)}</span>' if phase else ""
    st.markdown(
        f'<div class="fl-empty">{phase_html}'
        f'<h3 class="fl-empty-title">{_esc(title)}</h3>'
        f'<p class="fl-empty-message">{_esc(message)}</p>'
        "</div>",
        unsafe_allow_html=True,
    )


def render_footer() -> None:
    st.markdown(
        '<div class="fl-footer">'
        "FinLens AI. Educational only, not investment advice. "
        "Market data comes from Yahoo Finance and is unofficial."
        "</div>",
        unsafe_allow_html=True,
    )


def render_nav() -> None:
    """Compact in-app navigation that works with hidden Streamlit header chrome."""
    pages = nav_pages()
    cols = st.columns(len(_NAV_ITEMS))
    for col, (key, label) in zip(cols, _NAV_ITEMS):
        with col:
            st.page_link(pages[key], label=label)
