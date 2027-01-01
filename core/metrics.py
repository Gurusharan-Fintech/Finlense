"""Plain-language metrics and deterministic company copy for FinLens AI.

Every number is paired with a plain label and a so-what line a student can
read without finance jargon. No investment advice, no hype.
"""

from __future__ import annotations

import math

import pandas as pd

from core.market import format_pct

_MISSING_HINT = "Not reported by Yahoo Finance."
_TONES = {"good", "bad", "neutral"}


def _to_float(value):
    try:
        if value is None or isinstance(value, bool):
            return None
        num = float(value)
    except (TypeError, ValueError):
        return None
    return num if math.isfinite(num) else None


def _safe_info(info) -> dict:
    return info if isinstance(info, dict) else {}


def _close_series(history) -> pd.Series:
    if not isinstance(history, pd.DataFrame) or history.empty or "Close" not in history.columns:
        return pd.Series(dtype="float64")
    return pd.to_numeric(history["Close"], errors="coerce").dropna()


def _money(value: float, info: dict) -> str:
    currency = str(info.get("currency") or "USD").strip().upper()
    prefix = "$" if currency in ("", "USD", "US$") else f"{currency} "
    return f"{prefix}{value:,.2f}"


def _card(label: str, value: str, hint: str, tone: str = "neutral") -> dict:
    return {
        "label": label,
        "value": value,
        "hint": hint,
        "tone": tone if tone in _TONES else "neutral",
    }


def _missing(label: str) -> dict:
    return _card(label, "N/A", _MISSING_HINT)


_ABBREVIATIONS = {"inc", "corp", "co", "ltd", "llc", "u.s", "st", "no", "dr", "mr", "jr", "sr", "e.g", "i.e"}


def _first_sentence(text: str, max_chars: int = 220) -> str:
    clean = " ".join(str(text or "").split())
    if not clean:
        return ""
    end = len(clean)
    search_from = 0
    while True:
        dot = clean.find(". ", search_from)
        if dot < 0:
            break
        last_word = clean[max(0, dot - 8) : dot].strip().lower().rsplit(" ", 1)[-1]
        # Initials such as "D.R." or "N.V." do not end a sentence
        if last_word in _ABBREVIATIONS or all(len(part) == 1 and part.isalpha() for part in last_word.split(".")):
            search_from = dot + 2
            continue
        end = dot + 1
        break
    first = clean[:end].strip().rstrip(".")
    if len(first) <= max_chars:
        return first + "."
    cut = first[:max_chars].rsplit(" ", 1)[0].rstrip(",;:")
    return cut + "..."


def _dividend_yield_fraction(info: dict):
    """Yahoo reports dividendYield in percent in some versions and as a fraction in others."""
    trailing = _to_float(info.get("trailingAnnualDividendYield"))
    if trailing is not None and 0 <= trailing <= 1:
        return trailing
    value = _to_float(info.get("dividendYield"))
    if value is None or value < 0:
        return None
    return value / 100.0 if value > 0.2 else value


def _card_by_label(metrics, label: str) -> dict:
    if isinstance(metrics, list):
        for card in metrics:
            if isinstance(card, dict) and card.get("label") == label:
                return card
    return {}


def build_at_a_glance(info: dict, history: pd.DataFrame) -> list[dict]:
    """Return 8 stat cards with plain labels, clean values, and so-what hints."""
    info = _safe_info(info)
    closes = _close_series(history)
    price = float(closes.iloc[-1]) if not closes.empty else None
    start = float(closes.iloc[0]) if len(closes) > 1 else None

    cards: list[dict] = []

    if price is None:
        cards.append(_missing("Latest close"))
    else:
        cards.append(_card(
            "Latest close",
            _money(price, info),
            "The last price one share closed at.",
        ))

    if start is None or price is None or start == 0:
        cards.append(_missing("1-year change"))
    else:
        pct = (price - start) / start * 100.0
        verb = "rose" if pct >= 0 else "fell"
        cards.append(_card(
            "1-year change",
            format_pct(pct),
            f"The share price {verb} {abs(pct):.1f}% over the past year.",
            "good" if pct >= 0 else "bad",
        ))

    pe = _to_float(info.get("trailingPE"))
    if pe is None or pe <= 0:
        cards.append(_missing("P/E ratio"))
    else:
        cards.append(_card(
            "P/E ratio",
            f"{pe:.1f}x",
            f"You pay ${pe:.0f} for every $1 of yearly profit.",
        ))

    growth = _to_float(info.get("revenueGrowth"))
    if growth is None:
        cards.append(_missing("Revenue growth"))
    else:
        pct = growth * 100.0
        verb = "grew" if pct >= 0 else "fell"
        cards.append(_card(
            "Revenue growth",
            format_pct(pct),
            f"Sales {verb} {abs(pct):.1f}% in the latest quarter, compared with the same quarter a year earlier.",
            "good" if pct > 0 else ("bad" if pct < 0 else "neutral"),
        ))

    margin = _to_float(info.get("profitMargins"))
    if margin is None:
        cards.append(_missing("Profit margin"))
    else:
        pct = margin * 100.0
        if margin > 0:
            hint = f"Keeps {pct:.0f} cents of every $1 of sales."
        elif margin < 0:
            hint = "Spends more than it earns on each $1 of sales."
        else:
            hint = "Breaks even on each $1 of sales."
        cards.append(_card(
            "Profit margin",
            f"{pct:.1f}%",
            hint,
            "good" if margin > 0 else ("bad" if margin < 0 else "neutral"),
        ))

    debt_pct = _to_float(info.get("debtToEquity"))
    if debt_pct is None or debt_pct < 0:
        cards.append(_missing("Debt to equity"))
    else:
        ratio = debt_pct / 100.0
        cards.append(_card(
            "Debt to equity",
            f"{ratio:.2f}x",
            f"Owes ${ratio:.2f} for every $1 the owners put in.",
            "bad" if ratio > 2 else "neutral",
        ))

    dividend = _dividend_yield_fraction(info)
    if dividend is None:
        cards.append(_missing("Dividend yield"))
    else:
        pct = max(dividend, 0.0) * 100.0
        hint = (
            f"Pays {pct:.2f}% a year in cash to shareholders."
            if dividend > 0
            else "Does not pay a cash dividend right now."
        )
        cards.append(_card("Dividend yield", f"{pct:.2f}%", hint))

    if closes.empty:
        cards.append(_missing("52-week position"))
    else:
        high = float(closes.max())
        low = float(closes.min())
        if high <= low or price is None:
            cards.append(_missing("52-week position"))
        else:
            position = max(0.0, min(100.0, (price - low) / (high - low) * 100.0))
            below_high = max(0.0, (high - price) / high * 100.0)
            hint = (
                "At its 1-year high."
                if below_high < 0.05
                else f"Sits {below_high:.1f}% below its 1-year high of {_money(high, info)}."
            )
            cards.append(_card("52-week position", f"{position:.0f}% of range", hint))

    return cards


def valuation_note(info: dict) -> str:
    """Explain valuation in plain English without telling anyone what to buy."""
    info = _safe_info(info)
    pe = _to_float(info.get("trailingPE"))
    forward_pe = _to_float(info.get("forwardPE"))
    price_to_book = _to_float(info.get("priceToBook"))

    sentences: list[str] = []
    if pe is not None and pe > 0:
        sentences.append(f"A P/E of {pe:.1f}x means you pay ${pe:.0f} for every $1 of yearly profit.")
        if pe > 30:
            context = "above that mark, so the price assumes strong future profit."
        elif pe < 15:
            context = "below that mark, so the price assumes slower profit growth or higher risk."
        else:
            context = "close to that mark."
        sentences.append(f"For context, 20x is a rough middle ground, and {pe:.1f}x is {context}")

    if forward_pe is not None and forward_pe > 0:
        sentences.append(
            f"Using next year's expected profit, the P/E is {forward_pe:.1f}x."
        )

    if price_to_book is not None and price_to_book > 0:
        sentences.append(
            f"Price to book of {price_to_book:.1f}x compares the company's market value "
            "with the value of its assets reported on the books."
        )

    if not sentences:
        return "Yahoo Finance does not report enough valuation data to compare this price with profit or assets."
    return " ".join(sentences)


def plain_company_summary(info: dict, history: pd.DataFrame, metrics: list[dict]) -> str:
    """Deterministic 3-4 sentence plain-English company summary."""
    info = _safe_info(info)
    closes = _close_series(history)
    name = str(info.get("shortName") or info.get("longName") or "This company")
    first = _first_sentence(info.get("longBusinessSummary") or info.get("shortBusinessSummary") or "", 200)

    if first:
        about = first if first.lower().startswith(name.lower()) else f"{name} {first[0].lower()}{first[1:]}"
    else:
        sector = str(info.get("sector") or "").strip()
        industry = str(info.get("industry") or "").strip()
        if sector and industry:
            about = f"{name} works in {sector}, specifically {industry.lower()}."
        elif sector:
            about = f"{name} works in {sector}."
        else:
            about = f"{name} does not have a business description reported by Yahoo Finance."

    if len(closes) > 1 and float(closes.iloc[0]) != 0:
        pct = (float(closes.iloc[-1]) - float(closes.iloc[0])) / float(closes.iloc[0]) * 100.0
        verb = "rose" if pct >= 0 else "fell"
        price_sentence = f"Over the past year, the share price {verb} {abs(pct):.1f}%."
    else:
        price_sentence = "There is not enough price history to show a 1-year move."

    growth = _to_float(info.get("revenueGrowth"))
    margin = _to_float(info.get("profitMargins"))
    fundamentals = []
    if growth is not None:
        fundamentals.append(
            f"sales in the latest quarter {'grew' if growth >= 0 else 'fell'} "
            f"{abs(growth * 100.0):.0f}% on a year earlier"
        )
    if margin is not None:
        if margin > 0:
            fundamentals.append(f"it keeps {margin * 100.0:.0f} cents of every $1 of sales")
        elif margin < 0:
            fundamentals.append("it spends more than it earns on each $1 of sales")
    if fundamentals:
        joined = " and ".join(fundamentals)
        finance_sentence = f"{joined[0].upper()}{joined[1:]}."
    else:
        pe_card = _card_by_label(metrics, "P/E ratio")
        if pe_card.get("value") and pe_card.get("value") != "N/A":
            finance_sentence = f"{pe_card['value']} {pe_card['hint'].lower()}"
        else:
            finance_sentence = "Key profit and sales ratios are not reported by Yahoo Finance."

    pe = _to_float(info.get("trailingPE"))
    if pe is not None and pe > 0:
        context_sentence = valuation_note(info).split(". ", 1)[0]
        if not context_sentence.endswith("."):
            context_sentence += "."
    else:
        dividend_card = _card_by_label(metrics, "Dividend yield")
        if dividend_card.get("hint") and dividend_card.get("hint") != _MISSING_HINT:
            context_sentence = dividend_card["hint"]
        else:
            context_sentence = "Valuation and dividend details are not reported by Yahoo Finance."

    return " ".join([about, price_sentence, finance_sentence, context_sentence])


def three_things_to_know(info: dict, history: pd.DataFrame, metrics: list[dict]) -> list[str]:
    """Return exactly 3 short plain sentences built from reported facts."""
    info = _safe_info(info)
    closes = _close_series(history)
    name = str(info.get("shortName") or info.get("longName") or "This company")

    first = _first_sentence(info.get("longBusinessSummary") or info.get("shortBusinessSummary") or "", 130)
    if first:
        thing_one = first if first.lower().startswith(name.lower()) else f"{name} {first[0].lower()}{first[1:]}"
    else:
        sector = str(info.get("sector") or "").strip()
        thing_one = (
            f"{name} operates in {sector}."
            if sector
            else f"{name} does not have a business description reported by Yahoo Finance."
        )

    if len(closes) > 1 and float(closes.iloc[0]) != 0:
        start = float(closes.iloc[0])
        end = float(closes.iloc[-1])
        pct = (end - start) / start * 100.0
        high = float(closes.max())
        below = max(0.0, (high - end) / high * 100.0) if high else 0.0
        verb = "rose" if pct >= 0 else "fell"
        thing_two = (
            f"Over the past year the price {verb} {abs(pct):.1f}%, "
            f"and it sits {below:.1f}% below its 1-year high."
        )
    else:
        thing_two = "There is not enough price history to show how the share price moved."

    hints = []
    for label in ("Revenue growth", "Profit margin", "P/E ratio", "Debt to equity"):
        card = _card_by_label(metrics, label)
        hint = str(card.get("hint") or "")
        if hint and hint != _MISSING_HINT:
            hints.append(hint)
        if len(hints) == 2:
            break
    if hints:
        thing_three = " ".join(hints)
    else:
        thing_three = "Key sales, profit, and debt figures are not reported by Yahoo Finance."

    return [thing_one, thing_two, thing_three]
