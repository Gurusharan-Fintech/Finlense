"""Video registry for pre-generated analogy clips."""

from __future__ import annotations

import json
from functools import cache

from core.config import DATA_DIR


@cache
def _load_videos_uncached() -> list[dict]:
    path = DATA_DIR / "videos.json"
    try:
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        videos = payload.get("videos") if isinstance(payload, dict) else None
        if not isinstance(videos, list):
            return []
        return [dict(item) for item in videos if isinstance(item, dict)]
    except (OSError, UnicodeError, ValueError, TypeError, AttributeError):
        return []


def load_videos() -> list[dict]:
    """Return all registered videos, or [] if the file is missing or malformed."""
    return list(_load_videos_uncached())


def featured_videos(limit: int = 3) -> list[dict]:
    """Return the newest videos, up to limit."""
    if limit <= 0:
        return []
    videos = sorted(
        load_videos(),
        key=lambda item: str(item.get("created_at") or ""),
        reverse=True,
    )
    return videos[:limit]
