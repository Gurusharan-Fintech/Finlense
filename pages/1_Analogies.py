"""Analogies video hub: pick a target and niche, watch, and read the mapping."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

import streamlit as st

from core.niches import active_niches, days_since_refresh, days_until_refresh, refresh_cadence_days
from core.stocks import format_stock_label, search_stocks
from core.terms import search_terms
from core.videos import load_videos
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

_ROOT = Path(__file__).resolve().parent.parent
_PROPOSALS_PATH = _ROOT / "data" / "niche_proposals.json"


def _esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def _norm_id(value) -> str:
    return str(value or "").strip().lower().replace(".", "-")


def _youtube_id(value) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "", str(value or ""))


def _local_video_path(local_file):
    raw = str(local_file or "").strip()
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = _ROOT / path
    return path if path.is_file() else None


def _load_proposals() -> dict:
    try:
        with _PROPOSALS_PATH.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        if isinstance(payload, dict):
            return payload
    except (OSError, UnicodeError, ValueError, TypeError):
        pass
    return {}


def _find_video(videos: list[dict], target_type: str, target_id: str, niche_id: str):
    kind = str(target_type or "").strip().lower()
    target = _norm_id(target_id)
    for video in videos:
        if (
            str(video.get("target_type", "")).strip().lower() == kind
            and _norm_id(video.get("target_id")) == target
            and str(video.get("niche_id", "")) == niche_id
        ):
            return video
    return None


def _select_target(target_type: str, target_id: str, niche_id: str = "") -> None:
    # Widget-bound session_state keys can only be written before their widgets
    # are instantiated, so queue the selection and apply it at the top of main().
    st.session_state["analogy_pending"] = {
        "target_type": target_type,
        "target_id": target_id,
        "niche_id": niche_id,
    }
    st.rerun()


def _render_youtube_player(youtube_id: str, title: str) -> None:
    safe_id = _esc(youtube_id)
    safe_title = _esc(title)
    st.components.v1.html(
        '<div style="max-width:360px;margin:0 auto;">'
        '<div style="position:relative;padding-bottom:177.78%;height:0;overflow:hidden;'
        'border:3px solid #111111;border-radius:18px;box-shadow:5px 5px 0 #111111;'
        'background:#111111;">'
        f'<iframe src="https://www.youtube-nocookie.com/embed/{safe_id}" '
        f'title="{safe_title}" allow="accelerometer; encrypted-media; picture-in-picture" '
        'allowfullscreen style="position:absolute;top:0;left:0;width:100%;height:100%;border:0;">'
        "</iframe></div></div>",
        height=640,
    )


def _render_video(video: dict, niche_name: str) -> None:
    title = str(video.get("title") or video.get("target_label") or "Analogy video")
    target_label = str(video.get("target_label") or "")
    youtube_id = _youtube_id(video.get("youtube_id"))
    local_path = _local_video_path(video.get("local_file"))

    chips = render_chip(niche_name, "lime")
    if target_label:
        chips += render_chip(target_label, "paper")
    created = str(video.get("created_at") or "")
    if created:
        chips += render_chip(created, "ink")

    st.markdown(
        '<div class="fl-card fl-card-shadow" style="margin-bottom:0.9rem;">'
        f'<div>{chips}</div>'
        f'<h3 class="fl-card-title" style="margin-top:0.55rem;">{_esc(title)}</h3>'
        "</div>",
        unsafe_allow_html=True,
    )

    if youtube_id:
        _render_youtube_player(youtube_id, title)
    elif local_path is not None:
        st.video(str(local_path))
    else:
        render_empty_state(
            "Video file not published yet",
            "This analogy is registered, but its video is not uploaded or stored locally yet. "
            "Pick another target or niche from the shelf below.",
            phase="Video",
        )
        return

    script = video.get("script") or {}
    hook = str(script.get("hook") or "")
    punchline = str(script.get("punchline") or "")
    if hook or punchline:
        lines = ""
        if hook:
            lines += f'<p class="fl-quiet"><strong>Hook:</strong> {_esc(hook)}</p>'
        if punchline:
            lines += f'<p class="fl-quiet"><strong>Punchline:</strong> {_esc(punchline)}</p>'
        st.markdown(f'<div class="fl-note">{lines}</div>', unsafe_allow_html=True)

    render_section_header(
        "How the analogy maps",
        "Each line from the video paired with what it means in finance.",
    )
    beats = script.get("beats") or []
    if not isinstance(beats, list):
        beats = []
    if not beats:
        render_empty_state(
            "No beat breakdown yet",
            "This video does not include a beat-by-beat script.",
            phase="Breakdown",
        )
        return
    for index, beat in enumerate(beats, start=1):
        if not isinstance(beat, dict):
            continue
        caption = str(beat.get("caption") or "")
        finance_point = str(beat.get("finance_point") or "")
        if not caption and not finance_point:
            continue
        st.markdown(
            '<div class="fl-card fl-card-shadow" style="margin-bottom:0.8rem;">'
            + render_chip(f"Beat {index}", "lime")
            + f'<p class="fl-card-title" style="margin-top:0.55rem;">{_esc(caption)}</p>'
            + f'<p class="fl-card-body">{_esc(finance_point)}</p>'
            + "</div>",
            unsafe_allow_html=True,
        )


def _render_target_picker(videos: list[dict], selected_niche_id: str) -> tuple[str, str]:
    render_section_header("2. Pick a target", "Choose a company or a concept to explain.")
    target_type = st.radio(
        "Target type",
        ("Company", "Concept"),
        horizontal=True,
        key="analogy_target_type",
    )
    kind = "company" if target_type == "Company" else "concept"
    query = st.text_input(
        f"Search a {kind}",
        key=f"analogy_{kind}_query",
        placeholder="Apple, AAPL, NVIDIA..." if kind == "company" else "EBITDA, DCF, beta...",
    )

    ready_rows = []
    seen_ready = set()
    for video in videos:
        if str(video.get("target_type", "")).strip().lower() != kind:
            continue
        target_id = str(video.get("target_id") or "")
        if not target_id or target_id in seen_ready:
            continue
        if selected_niche_id and str(video.get("niche_id", "")) != selected_niche_id:
            continue
        seen_ready.add(target_id)
        ready_rows.append((target_id, str(video.get("target_label") or target_id)))

    if ready_rows:
        st.caption("Video ready in this niche")
        cols = st.columns(min(4, len(ready_rows)))
        for col, (target_id, target_label) in zip(cols, ready_rows):
            with col:
                if st.button(target_label, key=f"analogy_ready_{kind}_{target_id}", use_container_width=True):
                    _select_target(target_type, target_id)

    if kind == "company":
        matches = search_stocks(query, limit=8)
        selected_id = str(st.session_state.get("analogy_company_id", "") or "")
        label_for = format_stock_label
    else:
        matches = search_terms(query=query, limit=8)
        selected_id = str(st.session_state.get("analogy_concept_id", "") or "")
        label_for = lambda item: str(item.get("term") or item.get("id") or "")

    if not matches:
        st.caption("No matches for that search.")
    else:
        st.caption("Search results" if query.strip() else "Popular targets")
        for item in matches:
            item_id = str(item.get("symbol") or item.get("id") or "")
            label = label_for(item)
            if st.button(label, key=f"analogy_pick_{kind}_{item_id or label}"):
                _select_target(target_type, item_id)

    if selected_id:
        st.markdown(
            f'<div class="fl-note" style="margin-top:0.7rem;">'
            + render_chip(f"Selected {kind}", "lime")
            + f'<span style="margin-left:0.5rem;font-weight:700;">{_esc(selected_id)}</span>'
            + "</div>",
            unsafe_allow_html=True,
        )
    return target_type, selected_id


def _render_niche_picker(niches: list[dict], videos: list[dict]) -> str:
    render_section_header("1. Pick a niche", "Formats rotate on a 14-day cycle.")
    since = days_since_refresh()
    until = days_until_refresh()
    cadence = refresh_cadence_days()
    current_niche = niches[0] if niches else None
    current_id = str(current_niche.get("id", "")) if current_niche else ""

    if current_niche:
        st.markdown(
            '<div class="fl-card fl-card-shadow" style="margin-bottom:0.9rem;">'
            + render_chip("Current fortnight", "lime")
            + f'<h3 class="fl-card-title" style="margin-top:0.55rem;">{_esc(current_niche.get("name", ""))}</h3>'
            + f'<p class="fl-quiet">{_esc(current_niche.get("why_trending", ""))}</p>'
            + "</div>",
            unsafe_allow_html=True,
        )
    st.markdown(
        render_stat_card(
            "Refresh badge",
            f"Niches updated {since} days ago, next refresh in {until} days",
            f"On a {cadence}-day cycle. {len(niches)} active niches.",
        ),
        unsafe_allow_html=True,
    )

    if not niches:
        st.session_state["analogy_niche_id"] = ""
        return ""
    niche_map = {str(item.get("id", "")): item for item in niches}
    niche_ids = [str(item.get("id", "")) for item in niches]
    if st.session_state.get("analogy_niche_id") not in niche_map:
        st.session_state["analogy_niche_id"] = current_id or niche_ids[0]

    def _niche_label(niche_id: str) -> str:
        name = str(niche_map.get(niche_id, {}).get("name") or niche_id)
        return f"{name} (current fortnight)" if niche_id == current_id else name

    selected = st.selectbox(
        "Active niche",
        options=niche_ids,
        format_func=_niche_label,
        key="analogy_niche_id",
    )
    niche = niche_map.get(selected, {})
    st.markdown(
        '<div class="fl-card" style="margin-top:0.7rem;">'
        + render_chip(str(niche.get("name", "")), "paper")
        + f'<p class="fl-card-body" style="margin-top:0.55rem;">{_esc(niche.get("description", ""))}</p>'
        + f'<p class="fl-quiet">{_esc(niche.get("visual_style", ""))}</p>'
        + "</div>",
        unsafe_allow_html=True,
    )
    return selected


def _render_video_shelf(videos: list[dict], niche_id: str, niche_name: str) -> None:
    render_section_header(
        "Video shelf",
        f"Registered videos in {niche_name or 'the active niche'}.",
    )
    shelf = [item for item in videos if str(item.get("niche_id", "")) == niche_id]
    if not shelf:
        render_empty_state(
            "No videos in this niche yet",
            "Pick another niche above or check back after the next video batch.",
            phase="Shelf",
        )
        return

    for start in range(0, len(shelf), 3):
        cols = st.columns(min(3, len(shelf) - start))
        for col, item in zip(cols, shelf[start : start + 3]):
            with col:
                youtube_id = _youtube_id(item.get("youtube_id"))
                local_path = _local_video_path(item.get("local_file"))
                if youtube_id:
                    st.markdown(render_video_card(item), unsafe_allow_html=True)
                else:
                    title = _esc(item.get("title") or item.get("target_label") or "Analogy video")
                    target = _esc(item.get("target_label") or "")
                    chips = render_chip(target, "lime") if target else ""
                    st.markdown(
                        '<article class="fl-video-card">'
                        '<div class="fl-video-placeholder">'
                        + render_chip("Local video", "paper")
                        + f'<p class="fl-video-placeholder-title">{title}</p>'
                        + "</div>"
                        f'<div class="fl-video-meta">{chips}'
                        f'<p class="fl-video-title">{title}</p>'
                        + "</div></article>",
                        unsafe_allow_html=True,
                    )
                    if local_path is not None:
                        with st.expander("Play inline"):
                            st.video(str(local_path))
                if st.button(
                    "Watch this video",
                    key=f"analogy_shelf_{_norm_id(item.get('id', ''))}",
                    use_container_width=True,
                ):
                    target_type = "Company" if str(item.get("target_type", "")).lower() == "company" else "Concept"
                    _select_target(target_type, str(item.get("target_id") or ""), niche_id)


def _render_refresh_proposals() -> None:
    render_section_header(
        "Niche refresh and proposals",
        "New formats are queued every 14 days and go live only after approval.",
    )
    payload = _load_proposals()
    pending = [
        dict(item)
        for item in (payload.get("proposals") or [])
        if isinstance(item, dict)
    ]
    if payload.get("status") != "pending":
        pending = []

    if not pending:
        render_empty_state(
            "No proposals awaiting approval",
            "The next 14-day job will write candidate niches here for review.",
            phase="Approvals",
        )
        return

    st.markdown(
        '<div class="fl-note" style="margin-bottom:0.9rem;">'
        + render_chip("Awaiting approval", "blue")
        + '<span style="margin-left:0.5rem;">Pending proposals are not active. '
        'Run <span class="fl-note-mono">python scripts/refresh_niches.py --approve</span> '
        "to promote them into the active niche set.</span>"
        "</div>",
        unsafe_allow_html=True,
    )
    for proposal in pending:
        st.markdown(
            '<div class="fl-card fl-card-shadow" style="margin-bottom:0.8rem;">'
            + render_chip("Awaiting approval", "blue")
            + render_chip(str(proposal.get("name", "")), "paper")
            + f'<h3 class="fl-card-title" style="margin-top:0.55rem;">{_esc(proposal.get("name", ""))}</h3>'
            + f'<p class="fl-card-body">{_esc(proposal.get("description", ""))}</p>'
            + f'<p class="fl-quiet"><strong>Why propose it:</strong> {_esc(proposal.get("reason", ""))}</p>'
            + f'<p class="fl-quiet">{_esc(proposal.get("why_trending", ""))}</p>'
            + "</div>",
            unsafe_allow_html=True,
        )


def main() -> None:
    render_nav()
    render_hero(
        "Analogies",
        "Watch a short video in a trending niche that makes a company or a concept click.",
    )
    st.markdown(
        '<div class="fl-note">'
        "Pick a company or a concept, choose a niche, and watch a 30-45 second analogy video. "
        "The breakdown underneath maps every beat back to the finance."
        "</div>",
        unsafe_allow_html=True,
    )

    pending = st.session_state.pop("analogy_pending", None)
    if isinstance(pending, dict):
        kind = pending.get("target_type")
        if kind in ("Company", "Concept"):
            st.session_state["analogy_target_type"] = kind
        target_id = str(pending.get("target_id") or "")
        if target_id:
            if st.session_state.get("analogy_target_type") == "Company":
                st.session_state["analogy_company_id"] = target_id
            else:
                st.session_state["analogy_concept_id"] = target_id
        niche_id = str(pending.get("niche_id") or "")
        if niche_id:
            st.session_state["analogy_niche_id"] = niche_id

    videos = load_videos()
    niches = active_niches()
    niche_map = {str(item.get("id", "")): item for item in niches}

    if "analogy_target_type" not in st.session_state and videos:
        first = videos[0]
        kind = "Company" if str(first.get("target_type", "")).strip().lower() == "company" else "Concept"
        st.session_state["analogy_target_type"] = kind
        if kind == "Company":
            st.session_state["analogy_company_id"] = str(first.get("target_id") or "")
        else:
            st.session_state["analogy_concept_id"] = str(first.get("target_id") or "")
        if str(first.get("niche_id", "")) in niche_map:
            st.session_state["analogy_niche_id"] = str(first.get("niche_id", ""))
    if "analogy_target_type" not in st.session_state:
        st.session_state["analogy_target_type"] = "Company"

    selected_niche_id = _render_niche_picker(niches, videos)
    target_type, target_id = _render_target_picker(videos, selected_niche_id)

    render_section_header("3. Watch the analogy", "The matching video for your target and niche.")
    video = _find_video(videos, target_type, target_id, selected_niche_id)
    niche_name = str(niche_map.get(selected_niche_id, {}).get("name") or selected_niche_id)
    if video is not None:
        _render_video(video, niche_name)
    else:
        other_niches = sorted({
            str(item.get("niche_id", ""))
            for item in videos
            if str(item.get("target_type", "")).strip().lower() == target_type.lower()
            and _norm_id(item.get("target_id")) == _norm_id(target_id)
        })
        render_empty_state(
            "No video for this pair yet",
            "There is no registered video for this target in the selected niche. "
            "Try another niche or pick a target from the shelf below.",
            phase="Video hub",
        )
        if other_niches:
            st.caption("Available niches for this target")
            cols = st.columns(min(4, len(other_niches)))
            for col, niche_id in zip(cols, other_niches):
                with col:
                    label = str(niche_map.get(niche_id, {}).get("name") or niche_id)
                    if st.button(label, key=f"analogy_jump_niche_{niche_id}", use_container_width=True):
                        _select_target(target_type, target_id, niche_id)

    _render_video_shelf(videos, selected_niche_id, niche_name)
    _render_refresh_proposals()
    render_footer()


if __name__ == "__main__":
    main()
