"""14-day niche refresh job for FinLens AI.

Without flags, proposes 2-3 new short-video niches into data/niche_proposals.json
with status "pending". Nothing is activated until --approve is passed.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = ROOT / "data"
MAX_ACTIVE = 10
DEFAULT_PROPOSAL_COUNT = 3

NICHE_FIELDS = (
    "id",
    "name",
    "description",
    "why_trending",
    "visual_style",
    "hook_patterns",
    "caption_rules",
    "music_cue",
    "added_at",
    "active",
)

# Curated short-video formats. The job selects from this pool in a deterministic
# rotation so it works offline and does not depend on an LLM key or web access.
CURATED_POOL: list[dict] = [
    {
        "id": "subway-surfers-storytime",
        "name": "Subway Surfers Storytime",
        "description": "Endless-runner chase footage with a deadpan voiceover that treats a company's cash flow, debt, or moat like a game of dodging obstacles.",
        "why_trending": "Mobile game runner clips paired with storytime narration are a repeatable short-form format because the constant motion holds attention while the voiceover carries a story.",
        "visual_style": "Vertical 9:16 runner gameplay framing, lane swaps and near-misses timed to caption cuts, bold outlined sticker text, small coin counter that doubles as a numeric cue.",
        "hook_patterns": [
            "POV: you are running from your own debt schedule",
            "This company dodged three obstacles and still tripped on one",
            "The endless runner of compound interest",
        ],
        "caption_rules": "3 to 6 words per beat, one obstacle equals one financial risk, numbers in a small corner counter, plain-English payoff on the last beat.",
        "music_cue": "Upbeat chiptune or game-loop bed, ducked under narration, with a short hit on each lane swap.",
        "reason": "Runner gameplay plus storytime is still circulating across Reels and Shorts, and the obstacle-to-risk mapping makes cash burn and moats easy to picture.",
    },
    {
        "id": "luxury-car-showroom",
        "name": "Luxury Car Showroom",
        "description": "Showroom walkthrough that presents a stock or metric like a flagship vehicle, with trim levels standing in for valuation tiers and features standing in for fundamentals.",
        "why_trending": "Showroom and spec-sheet edits keep performing because viewers like comparing trims, price tags, and status symbols in a quick, visual format.",
        "visual_style": "Slow vertical camera glide across a showroom floor, clean spec-card overlays, mono price and multiple labels, hard cut to the feature highlight.",
        "hook_patterns": [
            "The base model of this business costs 18x earnings",
            "Trim levels of the same stock: value, growth, and hype",
            "What is under the hood of a 30% profit margin",
        ],
        "caption_rules": "One spec per beat, max 8 words, show the number in mono, close with the plain-English meaning of the spec.",
        "music_cue": "Low, polished showroom ambience with a crisp bass hit when the spec card locks in.",
        "reason": "Spec-sheet comparisons are a durable short-video hook and give a natural structure for contrasting valuation multiples and margins.",
    },
    {
        "id": "group-chat-drama",
        "name": "Group Chat Drama",
        "description": "Group chat screenshot story where invented friends argue over a ticker, a term, or a deal, and the last message lands the accurate finance definition.",
        "why_trending": "Group chat formats are cheap to remix and drive comments because viewers recognize the personalities and want to pick a side.",
        "visual_style": "Vertical phone screen with stacked message bubbles, typing dots before each reveal, tap-to-zoom on the final correction, high-contrast ink and lime accents.",
        "hook_patterns": [
            "The group chat when someone says EBITDA is cash",
            "Nobody asked, but here is the CFO in the chat",
            "One message that splits the whole portfolio",
        ],
        "caption_rules": "Short chat lines, one speaker per beat, keep the misconception obvious, reserve the correct term and definition for the final message.",
        "music_cue": "Soft notification pings under a light beat, single comedic sting on the correction message.",
        "reason": "Text-thread drama is a low-cost, high-retention format that fits common-mistake explanations especially well.",
    },
    {
        "id": "unboxing-reveals",
        "name": "Unboxing Reveals",
        "description": "Product unboxing pacing where each layer opened reveals one part of a company's business model or a term's definition.",
        "why_trending": "Unboxing videos keep completion rates high because the payoff is delayed in small, predictable steps that viewers want to see finish.",
        "visual_style": "Overhead vertical table shot, tight box-opening cuts, crisp sticker labels on each revealed object, mono numbers on the packaging.",
        "hook_patterns": [
            "Unboxing what a 10% net margin actually contains",
            "Inside the box: one share of this business",
            "The parts list behind a leveraged buyout",
        ],
        "caption_rules": "One revealed item and one finance line per beat, under 9 words, save the plain-English takeaway for the final layer.",
        "music_cue": "Light percussive bed with a short paper-tear or click sound on each reveal.",
        "reason": "The step-by-step reveal structure maps cleanly to revenue, costs, and profit without needing a lecture.",
    },
    {
        "id": "street-interviews",
        "name": "Street Interviews",
        "description": "Quick man-on-the-street questions where wrong answers set up a clean, 30-second correction of a finance idea.",
        "why_trending": "Reaction and interview clips spark debate in comments, and the guess-then-correct structure gives viewers a reason to stay to the end.",
        "visual_style": "Handheld vertical street framing, simple lower-third name tags, snap cut to a bold correction card on the last beat.",
        "hook_patterns": [
            "Ask five people what a P/E ratio means",
            "Can a stranger explain what EBITDA leaves out",
            "One question about beta, three very different answers",
        ],
        "caption_rules": "Short quoted answers, 5 to 8 words per beat, no jargon until the correction card states the accurate definition.",
        "music_cue": "Casual upbeat bed, muted under speech, single stinger on the correction.",
        "reason": "Guess-then-reveal interviews turn common misconceptions into a natural teaching moment.",
    },
    {
        "id": "restaurant-menu",
        "name": "Restaurant Menu",
        "description": "A menu board or order-up format that prices a company's revenue, debt, and profit like items on a menu, with a clear total at the end.",
        "why_trending": "Menu and receipt formats are widely reused because a familiar price list makes abstract numbers feel concrete in seconds.",
        "visual_style": "Vertical chalkboard or receipt layout, ink borders, mono prices, lime highlight on the item that matters, stamped total on the final beat.",
        "hook_patterns": [
            "The menu of what this company spends each year",
            "Order one share: here is the receipt",
            "A la carte: the cost of raising debt",
        ],
        "caption_rules": "One line item per beat, real number in mono, plain label next to it, total delivers the takeaway.",
        "music_cue": "Warm cafe instrumental with a soft chalk or stamp sound on each line item.",
        "reason": "Receipts and menus make margins and cash flow legible without extra chart decoration.",
    },
    {
        "id": "before-after-makeover",
        "name": "Before and After Makeover",
        "description": "A visual before-and-after transformation that shows what changes in a business or a portfolio when one financial decision is made.",
        "why_trending": "Before-and-after splits are an enduring short-form hook because the contrast communicates the point before the caption is read.",
        "visual_style": "Split vertical frame with a hard ink divider, matching left and right layouts, mono delta numbers, wipe transition on the reveal.",
        "hook_patterns": [
            "Before and after a company pays down its debt",
            "Same revenue, completely different cash flow",
            "What compounding does to the same $100",
        ],
        "caption_rules": "Label each side in 3 words, one number per side, state the driver of the change on the final beat.",
        "music_cue": "Rising instrumental under the wipe, clean hit on the final reveal.",
        "reason": "The split frame is a direct way to show cause and effect in valuation, leverage, and compounding.",
    },
    {
        "id": "calendar-countdown",
        "name": "Calendar Countdown",
        "description": "Day-by-day countdown to an earnings call, IPO, or dividend where each tick marks one step in the underlying finance mechanic.",
        "why_trending": "Countdown formats build anticipation and give viewers a reason to watch through to the final day.",
        "visual_style": "Vertical calendar grid with days crossing off in ink, bold date stamp, small progress bar, lime highlight on the deadline.",
        "hook_patterns": [
            "Three days until earnings: what actually moves",
            "Countdown to an IPO roadshow",
            "30 days of compound interest, day by day",
        ],
        "caption_rules": "One day and one finance line per beat, under 8 words, end with the deadline takeaway.",
        "music_cue": "Steady ticking percussion that resolves on the final day card.",
        "reason": "Time-based countdowns make event-driven concepts like earnings and IPOs easy to follow.",
    },
    {
        "id": "wrong-answers-quiz",
        "name": "Wrong Answers Only",
        "description": "Rapid multiple-choice card where three funny wrong answers get crossed out and the fourth card explains the real term.",
        "why_trending": "Quiz-style elimination clips invite viewers to answer in the comments and hold attention until the correct option appears.",
        "visual_style": "Stacked vertical answer cards with thick ink borders, red-free ink strike-throughs, lime highlight on the correct answer, beat counter.",
        "hook_patterns": [
            "Which one is actually a cash outflow",
            "Only one of these is a real moat",
            "Guess the multiple before the last card",
        ],
        "caption_rules": "One option per beat, max 7 words, explain why the correct option wins on the final card.",
        "music_cue": "Light game-show pulse with a short buzzer on each eliminated option and a clean chord on the answer.",
        "reason": "Elimination pacing turns a definition check into a quick, participatory clip.",
    },
]


def _read_json(path: Path, default: dict) -> dict:
    try:
        with path.open("r", encoding="utf-8") as fh:
            payload = json.load(fh)
        if isinstance(payload, dict):
            return payload
    except (OSError, UnicodeError, ValueError, TypeError):
        pass
    return dict(default)


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, indent=2, ensure_ascii=True)
        fh.write("\n")


def _niche_template(entry: dict, today: str) -> dict:
    """Build a full niche record plus the proposal-only reason field."""
    out = {field: entry.get(field) for field in NICHE_FIELDS}
    out["added_at"] = today
    out["active"] = False
    out["reason"] = str(entry.get("reason") or "Selected from current short-video formats.")
    return out


def propose_niches(data_dir: Path, count: int = DEFAULT_PROPOSAL_COUNT) -> list[dict]:
    """Write 2-3 pending niche proposals. Never modifies data/niches.json."""
    niches_payload = _read_json(data_dir / "niches.json", {"niches": []})
    proposals_payload = _read_json(data_dir / "niche_proposals.json", {"proposals": []})
    used_ids = {
        str(item.get("id", ""))
        for item in list(niches_payload.get("niches") or []) + list(proposals_payload.get("proposals") or [])
        if isinstance(item, dict) and item.get("id")
    }

    today = date.today().isoformat()
    start = sum(ord(char) for char in today) % max(1, len(CURATED_POOL))
    candidates = [
        CURATED_POOL[(start + index) % len(CURATED_POOL)]
        for index in range(len(CURATED_POOL))
        if CURATED_POOL[(start + index) % len(CURATED_POOL)]["id"] not in used_ids
    ]
    chosen = [_niche_template(item, today) for item in candidates[:count]]
    if not chosen:
        print("No unused niche candidates available; kept existing proposals.")
        return []

    payload = {
        "version": 1,
        "status": "pending",
        "proposed_at": today,
        "proposals": chosen,
    }
    _write_json(data_dir / "niche_proposals.json", payload)
    print(f"Proposed {len(chosen)} niche(s) awaiting approval in {data_dir / 'niche_proposals.json'}:")
    for item in chosen:
        print(f"  - {item['id']}: {item['name']} (pending)")
    return chosen


def approve_proposals(data_dir: Path) -> tuple[list[str], list[str]]:
    """Promote pending proposals into data/niches.json and retire oldest if > 10 active."""
    proposals_path = data_dir / "niche_proposals.json"
    niches_path = data_dir / "niches.json"
    proposals_payload = _read_json(proposals_path, {"status": "", "proposals": []})
    pending = [
        dict(item)
        for item in (proposals_payload.get("proposals") or [])
        if isinstance(item, dict)
    ]
    if proposals_payload.get("status") != "pending" or not pending:
        print("No pending proposals to approve.")
        return [], []

    niches_payload = _read_json(
        niches_path,
        {"version": 1, "updated_at": "", "cadence_days": 14, "niches": []},
    )
    niches = [
        dict(item)
        for item in (niches_payload.get("niches") or [])
        if isinstance(item, dict)
    ]
    existing_ids = {str(item.get("id", "")) for item in niches}
    today = date.today().isoformat()
    promoted: list[str] = []

    for proposal in pending:
        niche_id = str(proposal.get("id", ""))
        if not niche_id or niche_id in existing_ids:
            continue
        niche = {field: proposal.get(field) for field in NICHE_FIELDS}
        niche["added_at"] = today
        niche["active"] = True
        niches.append(niche)
        existing_ids.add(niche_id)
        promoted.append(niche_id)

    retired: list[str] = []
    active = [item for item in niches if item.get("active") is True]
    if len(active) > MAX_ACTIVE:
        # Oldest by added_at, preserving file order for equal dates.
        indexed = list(enumerate(niches))
        active_indexed = [(index, item) for index, item in indexed if item.get("active") is True]
        active_indexed.sort(key=lambda pair: (str(pair[1].get("added_at") or ""), pair[0]))
        excess = len(active_indexed) - MAX_ACTIVE
        for index, item in active_indexed[:excess]:
            niches[index]["active"] = False
            retired.append(str(item.get("id", "")))

    niches_payload["version"] = niches_payload.get("version", 1)
    niches_payload["updated_at"] = today
    niches_payload.setdefault("cadence_days", 14)
    niches_payload["niches"] = niches
    _write_json(niches_path, niches_payload)

    proposals_payload["status"] = "approved"
    proposals_payload["approved_at"] = today
    proposals_payload["proposals"] = []
    _write_json(proposals_path, proposals_payload)

    print(f"Approved {len(promoted)} niche(s) into {niches_path}:")
    for niche_id in promoted:
        print(f"  + {niche_id}")
    if retired:
        print(f"Retired {len(retired)} oldest active niche(s) to stay at {MAX_ACTIVE}:")
        for niche_id in retired:
            print(f"  - {niche_id}")
    print(f"Niche set updated_at set to {today}.")
    return promoted, retired


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Propose or approve FinLens video niches.")
    parser.add_argument(
        "--approve",
        action="store_true",
        help="Promote pending proposals into data/niches.json (never automatic).",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Directory holding niches.json and niche_proposals.json (default: data).",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=DEFAULT_PROPOSAL_COUNT,
        help="Number of proposals to generate, 2 or 3 (default: 3).",
    )
    args = parser.parse_args(argv)
    if args.approve:
        approve_proposals(args.data_dir)
    else:
        propose_niches(args.data_dir, count=max(2, min(3, args.count)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
