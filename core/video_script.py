"""Short-video script builder for FinLens AI analogies.

Grounded in core.market.company_snapshot or core.terms.get_term and shaped by
the visual language and hook patterns in data/niches.json. Tries Gemini once
per process, then falls back to a deterministic, niche-specific generator.
"""

from __future__ import annotations

import hashlib
import json
import re

from core import ai, market, terms
from core.config import DATA_DIR

CTA = "Follow FinLens AI to learn finance in your language."
MAX_CAPTION_WORDS = 12
_GEMINI_DISABLED = False

_NICHE_LABELS = {
    "roblox-brainrot": "Roblox Brainrot",
    "car-edits": "Car Edits",
    "perfume-ads": "Perfume Ads",
    "meme-formats": "Niche Meme Formats",
}

# Two plain business lines, written from the real Yahoo Finance summary for the
# seed universe. Any other ticker uses the first two sentences of its summary.
_COMPANY_LINES = {
    "AAPL": (
        "Makes the iPhone, Mac, iPad, and wearables.",
        "Sells services and accessories to the same customers.",
        "Phones, Macs, and wearables",
        "Ecosystem",
    ),
    "MSFT": (
        "Sells Windows, Office, Azure cloud, and business software.",
        "Also makes Xbox gaming and AI tools for companies.",
        "Windows, Azure, and Office",
        "Cloud",
    ),
    "NVDA": (
        "Builds AI chips and networking gear for data centers.",
        "Also makes graphics processors for gaming and design.",
        "AI chips and data center gear",
        "Acceleration",
    ),
    "TSLA": (
        "Designs and sells electric vehicles and energy storage.",
        "Also sells regulatory credits and charging and software services.",
        "Electric cars and energy storage",
        "Velocity",
    ),
    "AMZN": (
        "Runs online and physical retail with ads and subscriptions.",
        "Owns Amazon Web Services, a large cloud computing business.",
        "Online retail and AWS cloud",
        "Logistics",
    ),
    "GOOGL": (
        "Runs Google Search, YouTube, Android, and ads.",
        "Also sells Google Cloud and develops other technology bets.",
        "Search, YouTube, and Google Cloud",
        "Attention",
    ),
}

# Concise, fact-true caption slots for the six seed concepts. Other terms are
# derived from their own one_liner, explanation, example, formula and mistake.
_CONCEPT_SLOTS = {
    "acct-ebitda": (
        "EBITDA is rough cash operating profit",
        "Strip out interest, tax, and depreciation",
        "200 million net income, 320 million EBITDA",
        "Add back interest, taxes, and depreciation",
        "EBITDA is not the same as cash flow",
        "Operating Profit",
    ),
    "cf-dcf": (
        "DCF prices a business by its future cash",
        "Forecast cash, then discount it to today",
        "100 million a year at a 10 percent discount",
        "Future cash divided by one plus WACC",
        "A DCF output is an estimate, not a price",
        "Patience",
    ),
    "mkt-beta": (
        "Beta measures your swings against the market",
        "Beta of one moves with the index",
        "Beta 1.3 means 1.3 percent per 1 percent",
        "Covariance divided by market variance",
        "Low beta does not mean low total risk",
        "Volatility",
    ),
    "ib-ipo": (
        "An IPO is a company's first public share sale",
        "Banks price the shares, then trading begins",
        "20 million shares at 25 dollars, 500 million raised",
        "Gross proceeds equal shares times offer price",
        "Not every IPO dollar goes to the company",
        "Debut",
    ),
    "pe-leveraged-buyout": (
        "An LBO buys a firm mostly with borrowed money",
        "The company's own cash pays down the debt",
        "150 million equity, 350 million debt, 500 million deal",
        "Equity equals purchase price minus debt raised",
        "Debt is secured by the target, not the fund",
        "Leverage",
    ),
    "quant-sharpe-ratio": (
        "Sharpe is return per unit of volatility",
        "Subtract the risk-free rate, divide by swings",
        "10 percent return, 3 percent risk-free, Sharpe 0.5",
        "Excess return divided by standard deviation",
        "Match return periods before comparing Sharpes",
        "Balance",
    ),
}

_VISUAL_CUES = {
    "roblox-brainrot": [
        "Blocky avatar lobby with target logo block popping in",
        "Stat board zooms in with one big number",
        "Avatar levels up as the growth bar fills",
        "Coin counter ticks to show profit kept",
        "Boss card with the valuation multiple slides down",
    ],
    "car-edits": [
        "Low dashboard shot, speed ramp into the target badge",
        "Tachometer sweeps as the price tag locks in",
        "Speed lines accelerate with the revenue curve",
        "Close-up of the margin gauge holding steady",
        "Match cut to the valuation ticket on the windshield",
    ],
    "perfume-ads": [
        "Glossy bottle silhouette in slow motion with product name",
        "Soft light sweep across the market cap label",
        "Bubbles rise as the growth note appears",
        "Golden rim light on the margin inscription",
        "Sharp bass hit on the price per profit line",
    ],
    "meme-formats": [
        "Top text setup card with clean high-contrast type",
        "Split panel reveals the market cap on the bottom",
        "Chart cut from flat to steep on the growth number",
        "Reaction panel with the margin percentage",
        "Snap zoom into the final punchline card",
    ],
}


def _ascii(text) -> str:
    """Normalize to plain ASCII English with straight quotes."""
    raw = str(text or "")
    replacements = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u00d7": "x", "\u00a0": " ",
        "\u2022": "-", "\u2265": ">=", "\u2264": "<=", "\u03c3": "sigma",
    }
    for old, new in replacements.items():
        raw = raw.replace(old, new)
    raw = re.sub(r"[*`_~]", "", raw)
    raw = re.sub(r"[^\x20-\x7e]", " ", raw)
    return re.sub(r"\s+", " ", raw).strip()


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", _ascii(text))
    return [p.strip() for p in parts if len(p.strip()) > 8]


def _cap_caption(text: str, limit: int = MAX_CAPTION_WORDS) -> str:
    """Keep captions plain, short and readable on screen."""
    words = _ascii(text).split()
    if len(words) <= limit:
        return " ".join(words)
    # Drop a leading label prefix before cutting content words.
    for prefix in (
        "NPC definition:", "Unlock step:", "Lobby stats:", "Skill tree:", "Skill issue:",
        "Pit lane:", "Under the hood:", "Telemetry:", "Shift pattern:", "Red flag:",
        "Notes include", "Concentration:", "Blend:", "Wear warning:",
        "Me learning", "Then the mechanic:", "With real numbers:", "The formula:",
        "Plot twist:", "Scoreboard:", "Dashboard reads", "Margin holds",
    ):
        prefix_words = prefix.split()
        if words[: len(prefix_words)] == prefix_words:
            words = words[len(prefix_words) :]
            break
    return " ".join(words[:limit]).rstrip(",;:-")


def _fp(text: str, max_chars: int = 340) -> str:
    clean = _ascii(text)
    if len(clean) <= max_chars:
        return clean
    cut = clean[:max_chars].rsplit(" ", 1)[0]
    return cut.rstrip(",;:") + "."


def _pick_index(key: str, count: int) -> int:
    digest = hashlib.sha256(str(key).encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") % max(1, count)


def _fmt_money(value) -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return ""
    if num >= 1e12:
        return f"{num / 1e12:.1f} trillion dollars"
    if num >= 1e9:
        return f"{num / 1e9:.1f} billion dollars"
    if num >= 1e6:
        return f"{num / 1e6:.1f} million dollars"
    return ""


def _fmt_compact_money(value) -> str:
    try:
        num = float(value)
    except (TypeError, ValueError):
        return ""
    if num >= 1e12:
        return f"{num / 1e12:.1f}T"
    if num >= 1e9:
        return f"{num / 1e9:.1f}B"
    if num >= 1e6:
        return f"{num / 1e6:.1f}M"
    return ""


def _fmt_pct(value) -> str | None:
    try:
        return round(float(value) * 100.0, 1)
    except (TypeError, ValueError):
        return None


def _signed_pct(value: float) -> str:
    return f"up {abs(value):.1f} percent" if value >= 0 else f"down {abs(value):.1f} percent"


def _two_business_lines(snapshot: dict, ticker: str) -> tuple[str, str, str, str]:
    curated = _COMPANY_LINES.get(ticker)
    if curated:
        return curated
    sents = _sentences(snapshot.get("summary") or "")
    line1 = _fp(sents[0], 130) if sents else f"Operates in {snapshot.get('sector') or 'its industry'}."
    line2 = _fp(sents[1], 130) if len(sents) > 1 else "Serves customers across its main markets."
    caption = " ".join(_ascii(line1).split()[:8]).rstrip(",.;:")
    essence = str(snapshot.get("sector") or "Scale").split()[0]
    return line1, line2, caption, essence


def _company_facts(target_id: str) -> dict:
    snap = market.company_snapshot(target_id)
    info = snap.get("info") if isinstance(snap.get("info"), dict) else {}
    ticker = str(snap.get("ticker") or target_id).upper()
    name = _ascii(snap.get("name") or ticker)
    sector = _ascii(snap.get("sector") or "its sector")
    biz1, biz2, biz_caption, essence = _two_business_lines(snap, ticker)

    mcap = _fmt_money(snap.get("market_cap"))
    mcap_adj = mcap.replace(" dollars", " dollar") if mcap else "a multibillion dollar"
    mcap_short = _fmt_compact_money(snap.get("market_cap"))
    growth = _fmt_pct(info.get("revenueGrowth"))
    margin = _fmt_pct(info.get("profitMargins"))
    pe = None
    try:
        pe_val = float(info.get("trailingPE"))
        if 0 < pe_val < 10000:
            pe = round(pe_val, 1)
    except (TypeError, ValueError):
        pass

    growth_signed = _signed_pct(growth) if growth is not None else "roughly flat"
    growth_clean = (
        f"grew {abs(growth):.1f} percent" if growth > 0
        else (f"fell {abs(growth):.1f} percent" if growth < 0 else "was flat")
    ) if growth is not None else "had no reported change"
    cents = f"{max(0, int(round(margin)))} cents" if margin is not None else "an undisclosed share"
    pe_short = f"{pe:.0f} times earnings" if pe is not None else "an unpriced multiple"
    pe_price_short = f"{pe:.0f} dollars per profit dollar" if pe is not None else "its earnings multiple"
    change = snap.get("change_pct")
    change_line = f" The stock was {_signed_pct(change)} in the latest session." if isinstance(change, (int, float)) else ""

    fp_biz = _fp(f"{name} works in {sector.lower()}. {biz1} {biz2}")
    fp_mcap = _fp(
        f"Market cap is share price multiplied by all shares outstanding, about {mcap or 'not reported'} here. "
        "It is the market's price tag for the whole company, not cash sitting in a bank account."
        + change_line
    )
    fp_growth = _fp(
        f"Revenue in the latest quarter was {growth_signed} on the same quarter a year earlier." if growth is not None else "Revenue growth was not reported."
    ) + (
        " Revenue is top-line sales before costs, so growth by itself does not show how much profit survives."
        if growth is not None else " Check the latest filing before drawing conclusions."
    )
    fp_margin = _fp(
        f"A profit margin of {margin:.1f} percent means the company keeps about {cents} of every sales dollar "
        "after product costs, operating expenses, interest, and taxes."
        if margin is not None else
        "The profit margin was not reported, so compare revenue with operating costs in the annual filing."
    )
    fp_pe = _fp(
        f"A trailing P/E of {pe:.1f} means investors pay about {pe:.0f} dollars for each 1 dollar of annual profit. "
        "A high multiple can reflect expected growth, while a low one can reflect doubt or a cyclical peak."
        if pe is not None else
        "A P/E ratio compares share price with annual profit per share, and it is unavailable when profit is negative."
    )
    first_word = re.sub(r"[.,:]", "", name.split()[0]) if name else ticker
    if ".com" in first_word.lower():
        first_word = first_word.split(".")[0]
    return {
        "label": name, "short_label": first_word, "ticker": ticker, "sector": sector,
        "biz1": biz1, "biz2": biz2, "biz_caption": biz_caption, "essence": essence,
        "mcap": mcap or "a multibillion dollar", "mcap_adj": mcap_adj,
        "mcap_short": mcap_short or "big",
        "growth_signed": growth_signed, "growth_clean": growth_clean, "cents": cents,
        "pe_short": pe_short, "pe_price_short": pe_price_short,
        "fp_biz": fp_biz, "fp_mcap": fp_mcap, "fp_growth": fp_growth,
        "fp_margin": fp_margin, "fp_pe": fp_pe,
    }


def _concept_facts(target_id: str) -> dict:
    item = terms.get_term(target_id) or {}
    name = _ascii(item.get("term") or target_id)
    short = re.sub(r"\s*\([^)]*\)", "", name).strip() or name
    short = " ".join(_ascii(short).replace(",", "").split()[:2])
    one_liner = _ascii(item.get("one_liner") or f"{name} is a finance concept.")
    explanation = _ascii(item.get("explanation") or one_liner)
    example = _ascii(item.get("example") or "")
    formula = _ascii(item.get("formula") or "")
    mistake = _ascii(item.get("common_mistake") or "")

    sents = _sentences(explanation)
    ex_sents = _sentences(example)
    curated = _CONCEPT_SLOTS.get(target_id)

    if curated:
        meaning, mech, ex_cap, formula_cap, mistake_cap, essence = curated
    else:
        meaning = one_liner.split(":")[0] if ":" in one_liner else one_liner
        mech = sents[0] if sents else one_liner
        ex_cap = ex_sents[0] if ex_sents else "Check the worked example in the terms library"
        formula_cap = formula if formula else (sents[1] if len(sents) > 1 else one_liner)
        mistake_cap = mistake
        essence = short.split()[0]

    fp1 = _fp(one_liner + (" " + sents[0] if sents and sents[0] not in one_liner else ""))
    fp2 = _fp(" ".join(sents[:2]) if sents else one_liner)
    fp3 = _fp(example or ("In practice: " + one_liner))
    fp4 = _fp(
        (formula + ". " if formula else "") + (sents[2] if len(sents) > 2 else (sents[-1] if sents else one_liner))
    )
    fp5 = _fp(mistake or "Check the limits of this concept before using it in a model.")
    return {
        "label": name, "short_label": short, "ticker": short.upper(),
        "one_liner": one_liner, "essence": essence,
        "meaning": _cap_caption(meaning), "mech": _cap_caption(mech),
        "example": _cap_caption(ex_cap), "formula": _cap_caption(formula_cap),
        "mistake": _cap_caption(mistake_cap),
        "fp_biz": fp1, "fp_mcap": fp2, "fp_growth": fp3,
        "fp_margin": fp4, "fp_pe": fp5,
    }


def _niche_hook(niche: dict, facts: dict, target_type: str, target_id: str) -> str:
    patterns = niche.get("hook_patterns") or []
    idx = _pick_index(f"{niche.get('id')}:{target_id}", len(patterns)) if patterns else 0
    label = facts["label"]
    short = facts["short_label"]
    essence = facts["essence"]
    mcap_short = facts.get("mcap_short", "the top tier")
    pe_short = facts.get("pe_short", "the current multiple")
    nid = niche.get("id", "")

    if nid == "roblox-brainrot":
        if target_type == "company":
            options = (
                f"POV: {short} joined the lobby with {mcap_short} on the board",
                f"Bro really built {short} into {mcap_short}",
                f"The NPC explains {short} in one short clip",
            )
        else:
            options = (
                f"POV: your portfolio just unlocked {short}",
                f"Bro really thinks {short} means free money",
                f"The NPC explains {short} in one short clip",
            )
    elif nid == "car-edits":
        if target_type == "company":
            options = (
                f"{short} is in sixth gear at {mcap_short}",
                f"Watch the margins accelerate on {short}",
                f"What {pe_short} looks like at 120 mph",
            )
        else:
            options = (
                f"{short}, explained at full throttle",
                f"Watch the mechanics accelerate on {short}",
                f"What {short} looks like at 120 mph",
            )
    elif nid == "perfume-ads":
        if target_type == "company":
            options = (
                f"Introducing: {short}, Eau de {essence}",
                f"Smells like {pe_short}",
                f"For the founder who only wears {essence.lower()}",
            )
        else:
            options = (
                f"Introducing: {short}, Eau de {essence}",
                f"Smells like {short}",
                f"For the analyst who only wears {essence.lower()}",
            )
    elif nid == "meme-formats":
        if target_type == "company":
            options = (
                f"Me reading {short} numbers vs me after one line",
                f"Nobody: also nobody: the {short} CFO",
                f"The chart before {short} earnings vs the chart after",
            )
        else:
            options = (
                f"Me reading {short} vs me after one line",
                f"Nobody: also nobody: the {short} model",
                f"{short} before vs after the explanation",
            )
    else:
        options = (_ascii(patterns[idx]).replace("{term}", label) if idx < len(patterns) else f"{short} in 30 seconds",)
    return _ascii(options[idx % len(options)])


def _beats_for_niche(n_id: str, facts: dict, target_type: str) -> list[dict]:
    cues = _VISUAL_CUES.get(n_id, _VISUAL_CUES["roblox-brainrot"])
    if target_type == "company":
        raw = {
            "roblox-brainrot": [
                (f"{facts['ticker']} base: {facts['biz_caption']}", facts["fp_biz"]),
                (f"Scoreboard: {facts['mcap']} market cap", facts["fp_mcap"]),
                (f"Sales {facts['growth_clean']} in the latest quarter", facts["fp_growth"]),
                (f"Every sales dollar keeps {facts['cents']}", facts["fp_margin"]),
                (f"Price tag: {facts['pe_price_short']}", facts["fp_pe"]),
            ],
            "car-edits": [
                (f"Under the hood: {facts['biz_caption']}", facts["fp_biz"]),
                (f"Dashboard reads {facts['mcap']} market cap", facts["fp_mcap"]),
                (f"Revenue {facts['growth_clean']} in the latest quarter", facts["fp_growth"]),
                (f"Margin holds {facts['cents']} of every dollar", facts["fp_margin"]),
                (f"Ticket price: {facts['pe_short']}", facts["fp_pe"]),
            ],
            "perfume-ads": [
                (f"Signature scent: {facts['biz_caption']}", facts["fp_biz"]),
                (f"A {facts['mcap_adj']} bottle on the shelf", facts["fp_mcap"]),
                (f"Sales {facts['growth_clean']} in the latest quarter", facts["fp_growth"]),
                (f"{facts['cents']} of every dollar, retained", facts["fp_margin"]),
                (f"Priced at {facts['pe_short']}", facts["fp_pe"]),
            ],
            "meme-formats": [
                (f"Me: {facts['biz_caption']}", facts["fp_biz"]),
                (f"Also me: {facts['mcap']} market cap", facts["fp_mcap"]),
                (f"Chart: sales {facts['growth_clean']}", facts["fp_growth"]),
                (f"Margin: {facts['cents']} kept per dollar", facts["fp_margin"]),
                (f"Then the P/E prints {facts['pe_short']}", facts["fp_pe"]),
            ],
        }.get(n_id)
    else:
        raw = {
            "roblox-brainrot": [
                (f"NPC definition: {facts['meaning']}", facts["fp_biz"]),
                (f"Unlock step: {facts['mech']}", facts["fp_mcap"]),
                (f"Lobby stats: {facts['example']}", facts["fp_growth"]),
                (f"Skill tree: {facts['formula']}", facts["fp_margin"]),
                (f"Skill issue: {facts['mistake']}", facts["fp_pe"]),
            ],
            "car-edits": [
                (f"Pit lane: {facts['meaning']}", facts["fp_biz"]),
                (f"Under the hood: {facts['mech']}", facts["fp_mcap"]),
                (f"Telemetry: {facts['example']}", facts["fp_growth"]),
                (f"Shift pattern: {facts['formula']}", facts["fp_margin"]),
                (f"Red flag: {facts['mistake']}", facts["fp_pe"]),
            ],
            "perfume-ads": [
                (f"Plain note: {facts['meaning']}", facts["fp_biz"]),
                (f"Notes: {facts['mech']}", facts["fp_mcap"]),
                (f"Concentration: {facts['example']}", facts["fp_growth"]),
                (f"Blend: {facts['formula']}", facts["fp_margin"]),
                (f"Wear warning: {facts['mistake']}", facts["fp_pe"]),
            ],
            "meme-formats": [
                (f"Me learning {facts['short_label']}: {facts['meaning']}", facts["fp_biz"]),
                (f"Then the mechanic: {facts['mech']}", facts["fp_mcap"]),
                (f"With real numbers: {facts['example']}", facts["fp_growth"]),
                (f"The formula: {facts['formula']}", facts["fp_margin"]),
                (f"Plot twist: {facts['mistake']}", facts["fp_pe"]),
            ],
        }.get(n_id)
    if not raw:
        raw = [(facts["meaning"], facts["fp_biz"]), (facts["mech"], facts["fp_mcap"]),
               (facts["example"], facts["fp_growth"]), (facts["formula"], facts["fp_margin"]),
               (facts["mistake"], facts["fp_pe"])]
    return [
        {
            "caption": _cap_caption(caption),
            "visual_cue": cues[i],
            "finance_point": _fp(point),
            "duration": 0.0,
        }
        for i, (caption, point) in enumerate(raw)
    ]


def _punchline(n_id: str, facts: dict, target_type: str) -> str:
    short = facts["short_label"]
    if target_type == "company":
        table = {
            "roblox-brainrot": "Lobby rule: growth, margin, and price all matter",
            "car-edits": "Sixth gear looks fast until you check the price tag",
            "perfume-ads": f"Eau de {facts['essence']}: read the margin before the bottle",
            "meme-formats": f"The chart after: {facts['pe_price_short']}",
        }
    else:
        table = {
            "roblox-brainrot": f"Now {short} is unlocked, no respawn needed",
            "car-edits": f"Know the mechanic before you redline {short}",
            "perfume-ads": f"Eau de {facts['essence']}: the plain meaning lasts longest",
            "meme-formats": f"The template is funny, {short} is the lesson",
        }
    return _ascii(table.get(n_id, f"Now {short} makes sense in plain English"))


def _load_niche(niche_id: str) -> dict:
    try:
        with (DATA_DIR / "niches.json").open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        for niche in data.get("niches", []):
            if niche.get("id") == niche_id:
                return niche
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return {"id": niche_id, "name": _NICHE_LABELS.get(niche_id, niche_id), "hook_patterns": [], "visual_style": ""}


def _gemini_script_prompt(niche: dict, target_type: str, target_id: str, facts: dict) -> str:
    return (
        "You write short vertical-video scripts for FinLens AI, a plain-English financial literacy app. "
        "Use ONLY the supplied facts. No invented numbers, no hype, no emojis, no investment advice, "
        "no buy, sell, or hold calls. Use ASCII straight quotes only.\n"
        f"Format: {niche.get('name', niche_id_label(niche))}. "
        f"Visual style: {_ascii(niche.get('visual_style', ''))}. "
        f"Caption rules: {_ascii(niche.get('caption_rules', ''))}. "
        f"Hook patterns to match: {_ascii(' | '.join(niche.get('hook_patterns') or []))}.\n"
        f"Target type: {target_type}. Target: {facts['label']}. "
        f"Facts: {_ascii(' '.join(str(v) for k, v in facts.items() if k.startswith('fp_')))} "
        f"Numbers: {facts.get('mcap', '')} | {facts.get('growth_signed', '')} | "
        f"{facts.get('cents', '')} | {facts.get('pe_short', '')}.\n"
        "Return STRICT JSON with keys: hook (strong line for the first 2 seconds), "
        "beats (exact list of 5 objects with caption, visual_cue, finance_point), "
        "punchline. Every caption must be plain English of at most 12 words. "
        "Each finance_point must explain the real finance behind its beat in one or two plain sentences."
    )


def niche_id_label(niche: dict) -> str:
    return niche.get("id", "video")


def _parse_gemini_script(text: str, facts: dict) -> dict | None:
    raw = _ascii(text)
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.IGNORECASE).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(raw[start : end + 1])
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    hook = _ascii(data.get("hook"))
    punchline = _ascii(data.get("punchline"))
    beats = data.get("beats")
    if not hook or not punchline or not isinstance(beats, list) or len(beats) != 5:
        return None
    clean_beats = []
    for item in beats:
        if not isinstance(item, dict):
            return None
        caption = _cap_caption(item.get("caption"))
        point = _fp(item.get("finance_point") or facts["fp_biz"])
        if not caption or not point:
            return None
        clean_beats.append({
            "caption": caption,
            "visual_cue": _ascii(item.get("visual_cue") or "Motion graphic on the beat"),
            "finance_point": point,
            "duration": 0.0,
        })
    return {"hook": hook, "beats": clean_beats, "punchline": punchline}


def build_script(target_type: str, target_id: str, niche_id: str) -> dict:
    """Build the exact script object stored in data/videos.json."""
    global _GEMINI_DISABLED
    target_type = "concept" if str(target_type or "").strip().lower() in ("concept", "term", "concepts") else "company"
    target_id = _ascii(target_id).strip().upper() if target_type == "company" else _ascii(target_id).strip()
    niche = _load_niche(niche_id)
    facts = _company_facts(target_id) if target_type == "company" else _concept_facts(target_id)

    rule_hook = _niche_hook(niche, facts, target_type, target_id)
    rule_beats = _beats_for_niche(niche_id, facts, target_type)
    rule_punchline = _punchline(niche_id, facts, target_type)
    source = "rule"

    if not _GEMINI_DISABLED:
        generated = _gemini_script_prompt(niche, target_type, target_id, facts)
        try:
            parsed = _parse_gemini_script(ai.generate_text(generated, task="deck_copy", max_tokens=900), facts)
        except Exception:
            parsed = None
        if parsed is None:
            _GEMINI_DISABLED = True
        else:
            rule_hook, rule_beats, rule_punchline = parsed["hook"], parsed["beats"], parsed["punchline"]
            source = "gemini"

    words = len(rule_hook.split()) + sum(len(b["caption"].split()) for b in rule_beats)
    words += len(rule_punchline.split()) + len(CTA.split())
    duration_est = round(words * 0.42 + 8 * 0.22, 1)
    niche_name = _NICHE_LABELS.get(niche_id, niche.get("name", niche_id))
    short_niche = niche_name.split()[0]
    video_id = f"{target_id.lower()}-{niche_id}"
    title = f"{facts['label']} in {max(20, int(round(duration_est)))} seconds, {short_niche} style"

    return {
        "video_id": video_id,
        "target_type": target_type,
        "target_id": target_id,
        "target_label": facts["label"],
        "niche_id": niche_id,
        "title": title,
        "hook": rule_hook,
        "beats": rule_beats,
        "punchline": rule_punchline,
        "cta": CTA,
        "duration_est": duration_est,
        "source": source,
    }


def script_to_text(script: dict) -> str:
    """Full voiceover text: hook + beats + punchline + CTA."""
    if not isinstance(script, dict):
        return ""
    lines = [_ascii(script.get("hook"))]
    for beat in script.get("beats") or []:
        if isinstance(beat, dict):
            lines.append(_ascii(beat.get("caption")))
    lines.append(_ascii(script.get("punchline")))
    lines.append(_ascii(script.get("cta") or CTA))
    return " ".join(line for line in lines if line)
