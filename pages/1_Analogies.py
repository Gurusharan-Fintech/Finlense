"""Analogies video hub (Phase 3 placeholder)."""

import html

import streamlit as st

from core.niches import active_niches, days_since_refresh, days_until_refresh, refresh_cadence_days
from core.videos import featured_videos
from ui.components import (
    render_chip,
    render_empty_state,
    render_footer,
    render_hero,
    render_nav,
    render_section_header,
    render_stat_card,
    render_video_card,
)
from ui.theme import inject_theme

inject_theme()


def main() -> None:
    render_nav()
    render_hero(
        "Analogies",
        "Watch a short video in a trending niche that makes a company or a concept click.",
    )
    st.markdown(
        '<div class="fl-note">'
        "The goal here is simple: pick a company or a concept, choose a niche, and watch a "
        "30-45 second analogy video with a plain breakdown of how the analogy maps to the finance."
        "</div>",
        unsafe_allow_html=True,
    )

    niches = active_niches()
    current = niches[0] if niches else None
    until = days_until_refresh()
    since = days_since_refresh()
    cadence = refresh_cadence_days()

    render_section_header("Current niche", "New formats go live on a 14-day cycle.")
    left, right = st.columns([3, 2])
    with left:
        if current:
            st.markdown(
                '<div class="fl-card fl-card-shadow">'
                + render_chip(str(current.get("name", "Current niche")), "lime")
                + f'<h3 class="fl-card-title">{html.escape(str(current.get("name", "")))}</h3>'
                + f'<p class="fl-card-body">{html.escape(str(current.get("description", "")))}</p>'
                + f'<p class="fl-quiet">{html.escape(str(current.get("why_trending", "")))}</p>'
                + "</div>",
                unsafe_allow_html=True,
            )
        else:
            render_empty_state(
                "No active niche yet",
                "The niche list will appear here once it is loaded.",
                phase="Phase 3",
            )
    with right:
        st.markdown(
            render_stat_card(
                "Next refresh",
                f"In {until} days",
                f"Niches updated {since} days ago on a {cadence}-day cycle.",
            ),
            unsafe_allow_html=True,
        )
        st.markdown(
            render_stat_card(
                "Active niches",
                str(len(niches)),
                "Formats picked from current short-video trends.",
            ),
            unsafe_allow_html=True,
        )

    if niches:
        render_section_header("Niche set", "The formats on rotation this fortnight.")
        chips = "".join(
            render_chip(str(niche.get("name", "")), "paper") for niche in niches
        )
        st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)

    render_section_header("New this fortnight", "The latest analogy videos.")
    videos = featured_videos(3)
    if videos:
        st.markdown(
            '<div class="fl-grid-3">'
            + "".join(render_video_card(video) for video in videos)
            + "</div>",
            unsafe_allow_html=True,
        )
    else:
        render_empty_state(
            "Videos are coming in Phase 3",
            "Video scripts, voice, and vertical edits are not built yet. "
            "Use Home to explore companies and concepts in the meantime.",
            phase="Phase 3",
        )
    render_footer()


if __name__ == "__main__":
    main()
