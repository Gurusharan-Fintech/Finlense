"""Batch-render the 12 seed analogy videos and register them in data/videos.json.

Usage:
    python scripts/generate_videos.py
    python scripts/generate_videos.py --limit 2
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.video_render import render_video, video_duration
from core.video_script import build_script

SEEDS = [
    ("company", "AAPL", "roblox-brainrot"),
    ("company", "MSFT", "car-edits"),
    ("company", "NVDA", "perfume-ads"),
    ("company", "TSLA", "meme-formats"),
    ("company", "AMZN", "car-edits"),
    ("company", "GOOGL", "perfume-ads"),
    ("concept", "acct-ebitda", "roblox-brainrot"),
    ("concept", "cf-dcf", "meme-formats"),
    ("concept", "mkt-beta", "car-edits"),
    ("concept", "ib-ipo", "perfume-ads"),
    ("concept", "pe-leveraged-buyout", "roblox-brainrot"),
    ("concept", "quant-sharpe-ratio", "meme-formats"),
]
MAX_TOTAL_BYTES = 40 * 1024 * 1024


def load_registry(path: Path) -> list[dict]:
    """Return registered videos. A damaged file raises, so it is never overwritten."""
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))["videos"]


def merge_entries(existing: list[dict], new: list[dict]) -> list[dict]:
    """Add or update videos by id. Keeps every other video and any YouTube id."""
    merged = {item["id"]: item for item in existing}
    for item in new:
        old = merged.get(item["id"], {})
        merged[item["id"]] = {**item, "youtube_id": item["youtube_id"] or old.get("youtube_id", "")}
    return list(merged.values())


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate FinLens AI analogy videos")
    parser.add_argument("--limit", type=int, default=0, help="Generate only the first N seed videos")
    args = parser.parse_args()
    seeds = SEEDS[: max(0, args.limit)] if args.limit and args.limit > 0 else SEEDS

    video_dir = ROOT / "static" / "videos"
    video_dir.mkdir(parents=True, exist_ok=True)
    registry_path = ROOT / "data" / "videos.json"

    existing = load_registry(registry_path)
    today = date.today().isoformat()
    entries: list[dict] = []
    failures: list[str] = []
    total_bytes = 0

    for target_type, target_id, niche_id in seeds:
        video_id = f"{target_id.lower()}-{niche_id}"
        rel_path = f"static/videos/{video_id}.mp4"
        out_path = ROOT / rel_path
        try:
            script = build_script(target_type, target_id, niche_id)
            script["video_id"] = video_id
            render_video(script, str(out_path))
            duration = round(video_duration(str(out_path)), 2)
            size = out_path.stat().st_size
            total_bytes += size
            entries.append({
                "id": video_id,
                "target_type": target_type,
                "target_id": target_id,
                "target_label": script["target_label"],
                "niche_id": niche_id,
                "youtube_id": "",
                "local_file": rel_path,
                "title": script["title"],
                "script": script,
                "created_at": today,
                "duration": duration,
            })
            print(f"OK  {video_id:38s} {duration:5.2f}s  {size / 1024 / 1024:5.2f} MB  "
                  f"beats={[b['duration'] for b in script['beats']]}")
            if total_bytes >= MAX_TOTAL_BYTES:
                print("Stopping: payload reached the 40MB budget.")
                break
        except Exception as exc:
            failures.append(f"{video_id}: {exc}")
            print(f"FAIL {video_id}: {exc}")

    if entries:
        payload = {"version": 2, "updated_at": today, "videos": merge_entries(existing, entries)}
        tmp_path = registry_path.with_suffix(".tmp")
        with tmp_path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=True)
            fh.write("\n")
        os.replace(tmp_path, registry_path)
        for item in payload["videos"]:
            if item["youtube_id"] and any(item["id"] == new["id"] for new in entries):
                print(f"NOTE {item['id']}: the app still plays the old YouTube upload. Upload the new file and update its id.")

    print(f"Generated {len(entries)}/{len(seeds)} videos, total {total_bytes / 1024 / 1024:.2f} MB")
    if failures:
        print("Failures:")
        for item in failures:
            print("  " + item)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
