"""Company deck builder for FinLens AI.

Produces an 8-slide .pptx in the FinLens visual language using python-pptx.
All content comes from the shared Phase 1 contract inputs. Falls back to
deterministic rule-based copy when AI copy or market data is missing.
"""

from __future__ import annotations

import math
import re
from datetime import date
from io import BytesIO
from typing import Any

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_TICK_LABEL_POSITION
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

CANVAS = RGBColor(0xF6, 0xF4, 0xED)
INK = RGBColor(0x11, 0x11, 0x11)
PAPER = RGBColor(0xFF, 0xFF, 0xFF)
LIME = RGBColor(0xC7, 0xFF, 0x3D)
BLUE = RGBColor(0x2B, 0x4E, 0xFF)
MUTED = RGBColor(0x5A, 0x5A, 0x55)

HEX_CANVAS = "#F6F4ED"
HEX_INK = "#111111"
HEX_LIME = "#C7FF3D"
HEX_BLUE = "#2B4EFF"

SLIDE_W = 13.333
SLIDE_H = 7.5
MARGIN = 0.65
CONTENT_W = SLIDE_W - 2 * MARGIN
FONT = "Arial"
MONO = "Consolas"

SLIDE_TITLES = (
    "Title",
    "What it does",
    "Snapshot",
    "Price performance",
    "Financials",
    "Valuation",
    "Risks",
    "Takeaway",
)


def deck_outline() -> list[str]:
    """Return the 8 slide titles for UI preview."""
    return list(SLIDE_TITLES)


# -------------------- small helpers --------------------
def _str(value: Any, default: str = "") -> str:
    if value is None:
        return default
    try:
        if isinstance(value, float) and math.isnan(value):
            return default
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return text if text and text.lower() not in ("nan", "none", "n/a") else default


def _clip(text: str, limit: int = 190) -> str:
    text = " ".join(_str(text).split())
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def _num(value: Any) -> float | None:
    try:
        if value is None:
            return None
        num = float(value)
        if math.isnan(num) or math.isinf(num):
            return None
        return num
    except (TypeError, ValueError):
        return None


def _fmt_big(value: Any, prefix: str = "$") -> str:
    num = _num(value)
    if num is None:
        return "N/A"
    sign = "-" if num < 0 else ""
    num = abs(num)
    for scale, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "K")):
        if num >= scale:
            return f"{sign}{prefix}{num / scale:.2f}{suffix}"
    return f"{sign}{prefix}{num:,.0f}"


def _fmt_pct(value: Any, digits: int = 1) -> str:
    """Format a fraction (0.25 -> +25.0%)."""
    num = _num(value)
    return "N/A" if num is None else f"{num * 100:+.{digits}f}%"


def _fmt_change_pct(value: Any) -> str:
    """Format percent points from company_snapshot (0.52 -> +0.52%)."""
    num = _num(value)
    if num is None:
        return "N/A"
    return f"{num:+.2f}%" if abs(num) < 1 else f"{num:+.1f}%"


def _fmt_money(value: Any) -> str:
    num = _num(value)
    return "N/A" if num is None else f"${num:,.2f}"


def _fmt_mult(value: Any) -> str:
    num = _num(value)
    return "N/A" if num is None else f"{num:.1f}x"


def _info(info: dict, key: str) -> Any:
    if not isinstance(info, dict):
        return None
    return info.get(key)


def _debt_ratio(info: dict) -> float | None:
    """Yahoo reports debtToEquity in percent (79.5 means 0.795x)."""
    num = _num(_info(info, "debtToEquity"))
    return None if num is None else num / 100.0


def _metric_map(metrics: list[dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for item in metrics or []:
        if isinstance(item, dict) and _str(item.get("label")):
            out[_str(item.get("label")).lower()] = item
    return out


def _find_metric(metrics: list[dict], *needles: str) -> dict | None:
    mapped = _metric_map(metrics)
    for label, card in mapped.items():
        if any(needle in label for needle in needles):
            return card
    return None


def _copy_lines(copy: dict, key: str, fallback: list[str]) -> list[str]:
    raw = (copy or {}).get(key)
    if isinstance(raw, str):
        raw = [raw]
    if isinstance(raw, list):
        lines = [_clip(line, 220) for line in raw if _str(line)]
        if lines:
            return lines[:3]
    return [_clip(line, 220) for line in fallback if _str(line)][:3]


# -------------------- drawing primitives --------------------
def _rect(slide, x, y, w, h, fill, line=INK, line_pt=2.0, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shape = slide.shapes.add_shape(
        shape_type, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    if fill is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = fill
    if line is None or line_pt <= 0:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_pt)
    if rounded:
        try:
            shape.adjustments[0] = 0.12
        except (IndexError, ValueError):
            pass
    shape.shadow.inherit = False
    return shape


def _text(
    slide,
    x,
    y,
    w,
    h,
    value,
    size=14,
    bold=False,
    color=INK,
    align=PP_ALIGN.LEFT,
    font=FONT,
    valign=MSO_ANCHOR.TOP,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.03)
    frame.margin_right = Inches(0.03)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    frame.vertical_anchor = valign
    para = frame.paragraphs[0]
    para.alignment = align
    run = para.add_run()
    run.text = _str(value)
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return box


def _bullet_list(slide, x, y, w, h, lines, size=15, color=INK, gap=0.1):
    lines = [line for line in lines if _str(line)][:4]
    if not lines:
        return
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Inches(0.03)
    frame.margin_right = Inches(0.03)
    frame.margin_top = Inches(0.02)
    frame.margin_bottom = Inches(0.02)
    for idx, line in enumerate(lines):
        para = frame.paragraphs[0] if idx == 0 else frame.add_paragraph()
        para.space_after = Pt(gap * 72)
        run = para.add_run()
        run.text = "- " + _clip(line, 220)
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def _card(slide, x, y, w, h, label, value, hint="", accent=LIME, value_size=22):
    _rect(slide, x, y, w, h, PAPER, line=INK, line_pt=2.0, rounded=True)
    _rect(slide, x, y, w, 0.14, accent, line=None, line_pt=0)
    _text(slide, x + 0.16, y + 0.22, w - 0.32, 0.3, label, 11, True, MUTED)
    _text(slide, x + 0.16, y + 0.55, w - 0.32, 0.48, value, value_size, True, INK, font=MONO)
    if hint:
        _text(slide, x + 0.16, y + 1.10, w - 0.32, h - 1.20, _clip(hint, 135), 10.5, False, MUTED)


def _base_slide(prs, number, ticker, title, accent=LIME, source="Market data from Yahoo Finance."):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = CANVAS
    _rect(slide, 0, 0, SLIDE_W, 0.22, accent, line=INK, line_pt=1.5)
    _text(slide, MARGIN, 0.42, 8.5, 0.28, f"FinLens AI  /  {ticker}", 11, True, MUTED, font=MONO)
    _text(slide, MARGIN, 0.78, 11.2, 0.72, title, 33, True, INK)
    _rect(slide, SLIDE_W - 1.35, 0.44, 0.7, 0.42, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, SLIDE_W - 1.35, 0.50, 0.7, 0.30, f"{number:02d}", 13, True, INK, PP_ALIGN.CENTER, MONO)
    _rect(slide, 0, SLIDE_H - 0.38, SLIDE_W, 0.38, INK, line=None, line_pt=0)
    _text(
        slide, MARGIN, SLIDE_H - 0.32, 9.2, 0.26,
        f"Educational only. Not investment advice. {source}",
        9, False, CANVAS,
    )
    _text(slide, SLIDE_W - 2.3, SLIDE_H - 0.32, 1.65, 0.26, f"{ticker} / FinLens", 9, True, CANVAS, PP_ALIGN.RIGHT, MONO)
    return slide


# -------------------- optional chart --------------------
def _price_chart_png(history: Any, ticker: str) -> BytesIO | None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import pandas as pd

        if history is None or not hasattr(history, "empty") or history.empty:
            return None
        df = pd.DataFrame(history).copy()
        if "Close" not in df.columns:
            return None
        df["Close"] = pd.to_numeric(df["Close"], errors="coerce")
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
            df = df.dropna(subset=["Date", "Close"]).sort_values("Date")
            xs = df["Date"].tail(252)
            ys = df["Close"].tail(252)
        else:
            df = df.dropna(subset=["Close"])
            xs = range(len(df["Close"].tail(252)))
            ys = df["Close"].tail(252)
        if len(ys) < 2:
            return None

        fig, ax = plt.subplots(figsize=(7.6, 4.3), dpi=130)
        fig.patch.set_facecolor(HEX_CANVAS)
        ax.set_facecolor(HEX_CANVAS)
        ax.fill_between(xs, ys, color=HEX_BLUE, alpha=0.18)
        ax.plot(xs, ys, color=HEX_INK, linewidth=2.2)
        ax.set_title(f"{ticker} - closing price", loc="left", fontsize=13, fontweight="bold", color=HEX_INK, pad=10)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color(HEX_INK)
            ax.spines[side].set_linewidth(1.6)
        ax.tick_params(colors=HEX_INK, labelsize=9)
        ax.grid(axis="y", color="#DDDAD0", linewidth=0.8)
        try:
            fig.autofmt_xdate()
        except Exception:
            pass
        fig.tight_layout()
        out = BytesIO()
        fig.savefig(out, format="png", facecolor=HEX_CANVAS)
        plt.close(fig)
        out.seek(0)
        return out
    except Exception:
        return None


# -------------------- slide builders --------------------
def _slide_title(prs, ticker, name, snapshot, copy):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = CANVAS
    _rect(slide, 0, 0, SLIDE_W, 0.26, LIME, line=INK, line_pt=2)
    _rect(slide, 0, 0.26, 0.34, SLIDE_H - 0.64, INK, line=None, line_pt=0)
    _rect(slide, MARGIN + 0.2, 1.10, 2.35, 0.44, INK, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.2, 1.18, 2.35, 0.30, "COMPANY DECK", 11, True, PAPER, PP_ALIGN.CENTER, MONO)
    _text(slide, MARGIN + 0.2, 1.85, 11.4, 1.35, _clip(name or ticker, 60), 48, True, INK)
    _text(slide, MARGIN + 0.2, 3.25, 11.2, 0.65, ticker, 28, True, BLUE, font=MONO)
    sector = _str(snapshot.get("sector"))
    industry = _str(snapshot.get("industry"))
    caption = "  /  ".join(part for part in (sector, industry) if part)
    if caption:
        _text(slide, MARGIN + 0.2, 4.05, 11.0, 0.42, _clip(caption, 110), 14, False, MUTED)
    overview = _copy_lines(copy, "overview", [_str(snapshot.get("summary"))])
    _rect(slide, MARGIN + 0.2, 4.78, 10.8, 1.05, PAPER, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.45, 4.96, 10.3, 0.72, _clip(overview[0] if overview else "A plain-English look at the business, the numbers, and what matters.", 220), 15, False, INK)
    _rect(slide, 0, SLIDE_H - 0.38, SLIDE_W, 0.38, INK, line=None, line_pt=0)
    _text(slide, MARGIN, SLIDE_H - 0.32, 9.0, 0.26, "FinLens AI. Translates Wall Street into a walk down your street.", 9, False, CANVAS)
    _text(slide, SLIDE_W - 2.6, SLIDE_H - 0.32, 1.95, 0.26, date.today().isoformat(), 9, True, CANVAS, PP_ALIGN.RIGHT, MONO)
    return slide


def _slide_what(prs, ticker, snapshot, copy):
    slide = _base_slide(prs, 2, ticker, "What it does")
    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    summary = _str(snapshot.get("summary"))
    lines = _copy_lines(copy, "overview", [summary] if summary else ["Company description is not reported by Yahoo Finance."])

    _rect(slide, MARGIN, 1.72, 7.8, 3.35, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN, 1.72, 7.8, 0.16, LIME, line=None, line_pt=0)
    _text(slide, MARGIN + 0.24, 2.02, 7.3, 0.32, "In plain English", 13, True, MUTED)
    _bullet_list(slide, MARGIN + 0.24, 2.45, 7.25, 2.35, lines, size=16, gap=0.18)

    right_x = 8.72
    right_w = SLIDE_W - MARGIN - right_x
    facts = [
        ("Sector", _str(snapshot.get("sector")) or "N/A"),
        ("Industry", _str(snapshot.get("industry")) or "N/A"),
        ("Headquarters", _str(snapshot.get("country")) or "N/A"),
        ("Employees", _fmt_big(snapshot.get("employees"), "") if _num(snapshot.get("employees")) else "N/A"),
        ("Website", _clip(_str(snapshot.get("website")), 36) or "N/A"),
    ]
    y = 1.72
    for label, value in facts:
        _rect(slide, right_x, y, right_w, 0.61, PAPER, line=INK, line_pt=2, rounded=True)
        _text(slide, right_x + 0.16, y + 0.07, right_w - 0.32, 0.22, label.upper(), 9.5, True, MUTED)
        _text(slide, right_x + 0.16, y + 0.30, right_w - 0.32, 0.26, value, 12, True, INK)
        y += 0.71

    _rect(slide, MARGIN, 5.34, CONTENT_W, 1.22, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.24, 5.52, CONTENT_W - 0.48, 0.26, "Why it matters", 12, True, INK)
    _text(
        slide, MARGIN + 0.24, 5.86, CONTENT_W - 0.48, 0.55,
        _clip(
            f"{_str(snapshot.get('name')) or ticker} sits in {_str(snapshot.get('sector')) or 'an unlisted sector'}. "
            "Knowing the business line makes the numbers on the next slides easier to read.",
            240,
        ),
        14, False, INK,
    )
    return slide


def _slide_snapshot(prs, ticker, snapshot, metrics, copy):
    slide = _base_slide(prs, 3, ticker, "Snapshot", accent=BLUE)
    cards = [m for m in (metrics or []) if isinstance(m, dict)][:8]
    cols = 4
    gap = 0.22
    card_w = (CONTENT_W - gap * (cols - 1)) / cols
    card_h = 1.92
    for idx, item in enumerate(cards):
        row, col = divmod(idx, cols)
        x = MARGIN + col * (card_w + gap)
        y = 1.70 + row * (card_h + 0.22)
        tone = _str(item.get("tone"))
        accent = LIME if tone == "good" else (BLUE if tone == "bad" else PAPER)
        _card(
            slide, x, y, card_w, card_h,
            item.get("label", "Metric"),
            item.get("value", "N/A"),
            item.get("hint", ""),
            accent=accent,
            value_size=20,
        )
    if not cards:
        render_price = _fmt_money(snapshot.get("price"))
        _card(slide, MARGIN, 1.70, card_w, card_h, "Latest close", render_price, "The last price this stock closed at.")

    lines = _copy_lines(copy, "snapshot", []) or [
        f"Latest close {_fmt_money(snapshot.get('price'))}, daily change {_fmt_change_pct(snapshot.get('change_pct'))}, market cap {_fmt_big(snapshot.get('market_cap'))}.",
        "These numbers describe where the company stands today, not what it will do next.",
    ]
    _rect(slide, MARGIN, 6.02, CONTENT_W, 0.75, PAPER, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.2, 6.14, CONTENT_W - 0.4, 0.52, _clip(" ".join(lines[:2]), 250), 12, False, INK)
    return slide


def _slide_price(prs, ticker, snapshot, metrics, copy):
    slide = _base_slide(prs, 4, ticker, "Price performance")
    history = snapshot.get("history")
    png = _price_chart_png(history, ticker)

    _rect(slide, MARGIN, 1.70, 7.95, 4.85, PAPER, line=INK, line_pt=2, rounded=True)
    if png is not None:
        slide.shapes.add_picture(png, Inches(MARGIN + 0.12), Inches(1.88), width=Inches(7.7))
        try:
            png.close()
        except Exception:
            pass
    else:
        _text(slide, MARGIN + 0.3, 2.4, 7.3, 0.5, "Price chart not available", 20, True, INK)
        _text(slide, MARGIN + 0.3, 3.0, 7.3, 1.1, "Yahoo Finance did not return enough closing prices to draw a chart for this period.", 14, False, MUTED)

    right_x = 8.88
    right_w = SLIDE_W - MARGIN - right_x
    close_card = _find_metric(metrics or [], "close", "price")
    change_card = _find_metric(metrics or [], "1-year", "year change")
    week_card = _find_metric(metrics or [], "52-week")

    _card(slide, right_x, 1.70, right_w, 1.42, "Latest close", _str(close_card.get("value")) if close_card else _fmt_money(snapshot.get("price")), "", LIME, 22)
    _card(slide, right_x, 3.26, right_w, 1.42, "1-year change", _str(change_card.get("value")) if change_card else _str(snapshot.get("change_pct")) or "N/A", "", BLUE, 22)
    _card(slide, right_x, 4.82, right_w, 1.73, "52-week position", _str(week_card.get("value")) if week_card else "N/A", _str(week_card.get("hint")) if week_card else "Not reported by Yahoo Finance.", PAPER, 19)

    note = _copy_lines(copy, "snapshot", [])
    _text(
        slide, MARGIN, 6.66, CONTENT_W, 0.32,
        _clip(note[0] if note else "Price is only one part of the picture. Use the business and financial numbers for context.", 210),
        11, False, MUTED,
    )
    return slide


def _slide_financials(prs, ticker, snapshot, metrics, copy):
    slide = _base_slide(prs, 5, ticker, "Financials", accent=LIME)
    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    mapped = _metric_map(metrics)
    wanted = ("revenue growth", "profit margin", "debt", "dividend")
    picked = []
    for needle in wanted:
        for label, card in mapped.items():
            if needle in label and card not in picked:
                picked.append(card)
                break
    if not picked:
        picked = [m for m in (metrics or []) if isinstance(m, dict)][:4]

    card_w = 2.82
    gap = 0.22
    for idx, item in enumerate(picked[:4]):
        x = MARGIN + idx * (card_w + gap)
        _card(
            slide, x, 1.72, card_w, 1.85,
            item.get("label", "Metric"), item.get("value", "N/A"),
            item.get("hint", ""), accent=BLUE if idx % 2 else LIME, value_size=20,
        )

    de = _debt_ratio(info)
    raw_rows = [
        ("Revenue", _fmt_big(_info(info, "totalRevenue"))),
        ("Net income", _fmt_big(_info(info, "netIncomeToCommon"))),
        ("Operating margin", _fmt_pct(_info(info, "operatingMargins"))),
        ("Free cash flow", _fmt_big(_info(info, "freeCashflow"))),
        ("Debt to equity", "N/A" if de is None else f"{de:.2f}x"),
    ]
    _rect(slide, MARGIN, 3.82, 5.45, 2.80, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN, 3.82, 5.45, 0.15, INK, line=None, line_pt=0)
    _text(slide, MARGIN + 0.22, 4.08, 5.0, 0.3, "Reported figures", 13, True, INK)
    y = 4.50
    for label, value in raw_rows:
        _text(slide, MARGIN + 0.22, y, 2.9, 0.32, label, 12, False, MUTED)
        _text(slide, MARGIN + 3.10, y, 2.1, 0.32, value, 12, True, INK, PP_ALIGN.RIGHT, MONO)
        y += 0.40

    _rect(slide, 6.38, 3.82, SLIDE_W - MARGIN - 6.38, 2.80, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, 6.38, 3.82, SLIDE_W - MARGIN - 6.38, 0.15, LIME, line=None, line_pt=0)
    _text(slide, 6.62, 4.08, 5.8, 0.3, "What the numbers say", 13, True, INK)
    fallback = [
        f"Revenue: {_fmt_big(_info(info, 'totalRevenue'))}. Net income: {_fmt_big(_info(info, 'netIncomeToCommon'))}.",
        f"Profit margin: {_fmt_pct(_info(info, 'profitMargins'))}. That is how much of each sales dollar stays as profit.",
        "Figures come from Yahoo Finance and may be missing for some companies.",
    ]
    _bullet_list(slide, 6.62, 4.50, 5.8, 1.95, _copy_lines(copy, "financials", fallback), size=13, gap=0.10)
    return slide


def _slide_valuation(prs, ticker, snapshot, metrics, copy):
    slide = _base_slide(prs, 6, ticker, "Valuation", accent=BLUE)
    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    pe = _num(_info(info, "trailingPE"))
    fpe = _num(_info(info, "forwardPE"))
    pb = _num(_info(info, "priceToBook"))
    peg = _num(_info(info, "pegRatio"))

    if pe is not None and pe > 0:
        plain_pe = f"You pay ${pe:.1f} for every $1 of yearly profit."
    else:
        plain_pe = "P/E is not reported, so profit-based valuation cannot be compared here."
    if fpe is not None and pe is not None and pe > 0:
        direction = "lower" if fpe < pe else "higher"
        forward_note = f"Analysts expect earnings to move, so the forward P/E is {direction} at {fpe:.1f}x."
    else:
        forward_note = "Forward P/E is not reported by Yahoo Finance."

    fallback = [
        plain_pe,
        forward_note,
        "A high or low multiple is not automatically cheap or expensive. Compare it with the company's own history and peers.",
    ]
    lines = _copy_lines(copy, "valuation", fallback)

    _rect(slide, MARGIN, 1.72, 6.55, 4.85, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.28, 2.00, 6.0, 0.32, "Plain-language valuation", 13, True, INK)
    _bullet_list(slide, MARGIN + 0.28, 2.48, 5.95, 3.75, lines, size=16, gap=0.22)

    right_x = 7.48
    right_w = SLIDE_W - MARGIN - right_x
    tiles = [
        ("Trailing P/E", _fmt_mult(_info(info, "trailingPE")), "Price for $1 of annual profit."),
        ("Forward P/E", _fmt_mult(_info(info, "forwardPE")), "Price for $1 of next year's expected profit."),
        ("Price / book", _fmt_mult(_info(info, "priceToBook")), "Price against the value of assets on the books."),
        ("PEG ratio", _fmt_mult(_info(info, "pegRatio")), "P/E adjusted for expected growth."),
    ]
    y = 1.72
    for label, value, hint in tiles:
        _card(slide, right_x, y, right_w, 1.12, label, value, hint, accent=PAPER, value_size=19)
        y += 1.24
    return slide


def _slide_risks(prs, ticker, snapshot, metrics, copy):
    slide = _base_slide(prs, 7, ticker, "Risks")
    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    beta = _num(_info(info, "beta"))
    de = _debt_ratio(info)
    margin = _num(_info(info, "profitMargins"))
    fallback = []
    if beta is not None:
        fallback.append(f"Beta is {beta:.2f}. Above 1 means the share price tends to move more than the wider market.")
    if de is not None:
        fallback.append(f"Debt to equity is {de:.2f}x. Higher debt means more fixed obligations if sales slow down.")
    if margin is not None:
        fallback.append(f"Profit margin is {margin * 100:.1f}%. Thin margins leave less room when costs rise.")
    while len(fallback) < 3:
        fallback.append("Some company fields are not reported by Yahoo Finance. Check the latest filing for missing details.")
    lines = _copy_lines(copy, "risks", fallback)

    gap = 0.24
    card_w = (CONTENT_W - gap * 2) / 3
    for idx, line in enumerate(lines):
        x = MARGIN + idx * (card_w + gap)
        _rect(slide, x, 1.78, card_w, 3.90, PAPER, line=INK, line_pt=2, rounded=True)
        _rect(slide, x, 1.78, card_w, 0.55, BLUE if idx == 1 else INK, line=None, line_pt=0)
        _text(slide, x + 0.20, 1.90, card_w - 0.4, 0.32, f"WATCH POINT {idx + 1}", 11, True, PAPER, font=MONO)
        _text(slide, x + 0.20, 2.58, card_w - 0.4, 2.75, _clip(line, 240), 15, False, INK)

    _rect(slide, MARGIN, 5.92, CONTENT_W, 0.74, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.22, 6.08, CONTENT_W - 0.44, 0.44, "These are facts to check, not a prediction or a call on the stock.", 13, True, INK)
    return slide


def _slide_takeaway(prs, ticker, snapshot, metrics, copy):
    slide = _base_slide(prs, 8, ticker, "Takeaway")
    summary = _str(snapshot.get("summary"))
    fallback = _copy_lines(
        copy,
        "takeaway",
        [
            summary or f"{_str(snapshot.get('name')) or ticker} is covered here using Yahoo Finance figures.",
            f"Latest close {_fmt_money(snapshot.get('price'))} and market cap {_fmt_big(snapshot.get('market_cap'))}.",
            "Read the valuation and risk slides together before drawing your own conclusion.",
        ],
    )
    _rect(slide, MARGIN, 1.72, CONTENT_W, 2.55, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.30, 1.96, CONTENT_W - 0.6, 0.32, "The short version", 13, True, INK)
    _bullet_list(slide, MARGIN + 0.30, 2.40, CONTENT_W - 0.6, 1.65, fallback, size=18, gap=0.16)

    cards = [m for m in (metrics or []) if isinstance(m, dict) and _str(m.get("hint"))][:3]
    _text(slide, MARGIN, 4.52, CONTENT_W, 0.32, "Three things to remember", 14, True, INK)
    gap = 0.24
    card_w = (CONTENT_W - gap * 2) / 3
    for idx in range(3):
        x = MARGIN + idx * (card_w + gap)
        label = cards[idx].get("label", f"Point {idx + 1}") if idx < len(cards) else f"Point {idx + 1}"
        hint = cards[idx].get("hint", "Check the latest company filing for more detail.") if idx < len(cards) else "Check the latest company filing for more detail."
        _rect(slide, x, 4.94, card_w, 1.62, PAPER, line=INK, line_pt=2, rounded=True)
        _rect(slide, x, 4.94, 0.14, 1.62, BLUE if idx == 1 else LIME, line=None, line_pt=0)
        _text(slide, x + 0.28, 5.10, card_w - 0.44, 0.28, _str(label), 11, True, MUTED)
        _text(slide, x + 0.28, 5.45, card_w - 0.44, 0.98, _clip(hint, 150), 12, False, INK)
    return slide


def build_company_deck(
    ticker: str,
    snapshot: dict,
    metrics: list[dict],
    copy: dict,
) -> BytesIO:
    """Build the 8-slide FinLens company deck and return a BytesIO seeked to 0."""
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    metrics = metrics if isinstance(metrics, list) else []
    copy = copy if isinstance(copy, dict) else {}
    ticker = _str(ticker) or _str(snapshot.get("ticker")) or "COMPANY"
    name = _str(snapshot.get("name")) or ticker

    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    _slide_title(prs, ticker, name, snapshot, copy)
    _slide_what(prs, ticker, snapshot, copy)
    _slide_snapshot(prs, ticker, snapshot, metrics, copy)
    _slide_price(prs, ticker, snapshot, metrics, copy)
    _slide_financials(prs, ticker, snapshot, metrics, copy)
    _slide_valuation(prs, ticker, snapshot, metrics, copy)
    _slide_risks(prs, ticker, snapshot, metrics, copy)
    _slide_takeaway(prs, ticker, snapshot, metrics, copy)

    out = BytesIO()
    prs.save(out)
    out.seek(0)
    return out


# -------------------- company deck from SEC filings (website) --------------------
def _bar_chart(slide, y, h, labels, sales, profit):
    """Editable PowerPoint chart, in billions of dollars."""
    data = CategoryChartData(number_format='0.0')
    data.categories = labels
    data.add_series("Sales, $ billion", [None if v is None else v / 1e9 for v in sales])
    data.add_series("Profit, $ billion", [None if v is None else v / 1e9 for v in profit])
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(MARGIN), Inches(y), Inches(CONTENT_W), Inches(h), data
    ).chart
    chart.has_legend = True
    chart.legend.position = XL_LEGEND_POSITION.BOTTOM
    chart.legend.include_in_layout = False
    chart.value_axis.has_major_gridlines = False
    chart.value_axis.visible = False
    chart.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.font.size = Pt(12)
    for series, colour in zip(plot.series, (BLUE, INK)):
        series.invert_if_negative = False  # otherwise a loss is drawn white
        series.format.fill.solid()
        series.format.fill.fore_color.rgb = colour


def build_filing_deck(ticker: str, page: dict) -> BytesIO:
    """Company deck for the website, built only from SEC filings and Wikipedia."""
    source = "Figures from SEC filings."
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    _slide_title(prs, ticker, page["name"], {**page, "summary": page["about"]}, {})

    slide = _base_slide(prs, 2, ticker, "What it does", source=source)
    _text(slide, MARGIN, 1.8, CONTENT_W, 2.2, page["about"], 24, False, INK)
    _text(slide, MARGIN, 4.6, CONTENT_W, 0.9, f"Industry: {page['industry']}. Head office: {page['hq']}.", 16, True, INK)
    if page["source"]:
        _text(slide, MARGIN, 6.1, CONTENT_W, 0.5, f"Description: Wikipedia, CC BY-SA 4.0. {page['source']}", 11, False, MUTED)

    slide = _base_slide(prs, 3, ticker, "Key numbers", accent=BLUE, source=source)
    width = (CONTENT_W - 0.44) / 3
    for index, card in enumerate(page["cards"][:6]):
        row, col = divmod(index, 3)
        _card(slide, MARGIN + col * (width + 0.22), 1.75 + row * 2.4, width, 2.18, card["label"], card["value"], card["hint"])

    number = 4
    for title, rows, key in (("Sales and profit by year", page["annual"], "annual"), ("Recent quarters", page["quarters"][-5:], "quarters")):
        if rows:
            slide = _base_slide(prs, number, ticker, title, source=source)
            _bar_chart(slide, 1.6, 4.9, [row["end"][:7] for row in rows], [r["revenue"] for r in rows], [r["net_income"] for r in rows])
            _text(slide, MARGIN, 6.6, CONTENT_W, 0.3, "Labels show the month each period ended.", 11, False, MUTED)
            number += 1

    slide = _base_slide(prs, number, ticker, "What could go wrong", accent=BLUE, source=source)
    _rect(slide, MARGIN, 1.8, CONTENT_W, 2.0, PAPER, rounded=True)
    _text(slide, MARGIN + 0.3, 2.1, CONTENT_W - 0.6, 1.5, page["risk"], 24, True, INK)
    _text(slide, MARGIN, 4.3, CONTENT_W, 1.2, "This is one fact to check, not a prediction. The company lists its own risks in its annual report.", 16, False, INK)

    slide = _base_slide(prs, number + 1, ticker, "Check it yourself", source=source)
    names = {"10-K": "Annual report", "10-Q": "Quarterly report", "8-K": "Latest company news"}
    links = [f"{names[form]}, filed {item['filed']}: {item['url']}" for form, item in page["filings"].items()]
    _bullet_list(slide, MARGIN, 1.8, CONTENT_W, 4.4, links + ([f"Company: {page['website']}"] if page["website"] else []), size=14, gap=0.2)

    out = BytesIO()
    prs.save(out)
    out.seek(0)
    return out


# -------------------- concept deck (6 slides) --------------------
CONCEPT_SLIDE_TITLES = (
    "Title",
    "Definition",
    "How it works",
    "Worked example",
    "Formula and pitfalls",
    "Quick check",
)


def concept_deck_outline() -> list[str]:
    """Return the 6 slide titles for the concept deck preview."""
    return list(CONCEPT_SLIDE_TITLES)


def _concept_base_slide(prs, number, category, title, accent=LIME):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = CANVAS
    _rect(slide, 0, 0, SLIDE_W, 0.22, accent, line=INK, line_pt=1.5)
    _text(
        slide, MARGIN, 0.42, 9.4, 0.28,
        f"FinLens AI  /  CONCEPTS  /  {_clip(category or 'Finance', 44).upper()}",
        11, True, MUTED, font=MONO,
    )
    _text(slide, MARGIN, 0.78, 10.8, 0.72, title, 33, True, INK)
    _rect(slide, SLIDE_W - 1.35, 0.44, 0.7, 0.42, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, SLIDE_W - 1.35, 0.50, 0.7, 0.30, f"{number:02d}", 13, True, INK, PP_ALIGN.CENTER, MONO)
    _rect(slide, 0, SLIDE_H - 0.38, SLIDE_W, 0.38, INK, line=None, line_pt=0)
    _text(
        slide, MARGIN, SLIDE_H - 0.32, 9.2, 0.26,
        "Educational only. Not investment advice. FinLens AI.",
        9, False, CANVAS,
    )
    _text(slide, SLIDE_W - 2.3, SLIDE_H - 0.32, 1.65, 0.26, f"CONCEPT / {number:02d}", 9, True, CANVAS, PP_ALIGN.RIGHT, MONO)
    return slide


def _sentences(text: str, limit: int = 4) -> list[str]:
    text = _clip(text, 700)
    if not text:
        return []
    parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]
    return parts[:limit]


def _concept_title_slide(prs, term: dict):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = CANVAS
    _rect(slide, 0, 0, SLIDE_W, 0.26, LIME, line=INK, line_pt=2)
    _rect(slide, 0, 0.26, 0.34, SLIDE_H - 0.64, INK, line=None, line_pt=0)
    _rect(slide, MARGIN + 0.2, 1.02, 2.45, 0.44, INK, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.2, 1.10, 2.45, 0.30, "CONCEPT DECK", 11, True, PAPER, PP_ALIGN.CENTER, MONO)

    name = _str(term.get("term")) or "Financial concept"
    _text(slide, MARGIN + 0.2, 1.72, 11.4, 1.45, _clip(name, 68), 44, True, INK)
    caption = "  /  ".join(
        part for part in (
            _str(term.get("category")),
            _str(term.get("subcategory")),
            _str(term.get("difficulty")),
        ) if part
    )
    if caption:
        _text(slide, MARGIN + 0.2, 3.18, 11.0, 0.42, _clip(caption, 120), 14, True, BLUE)
    one_liner = _str(term.get("one_liner"))
    _rect(slide, MARGIN + 0.2, 4.05, 10.8, 1.45, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN + 0.2, 4.05, 0.16, 1.45, LIME, line=None, line_pt=0)
    _text(slide, MARGIN + 0.52, 4.30, 10.2, 0.95,
          _clip(one_liner or "A plain-English guide to this financial term.", 240), 17, False, INK)
    _rect(slide, 0, SLIDE_H - 0.38, SLIDE_W, 0.38, INK, line=None, line_pt=0)
    _text(slide, MARGIN, SLIDE_H - 0.32, 9.0, 0.26, "FinLens AI. Translates Wall Street into a walk down your street.", 9, False, CANVAS)
    _text(slide, SLIDE_W - 2.6, SLIDE_H - 0.32, 1.95, 0.26, date.today().isoformat(), 9, True, CANVAS, PP_ALIGN.RIGHT, MONO)
    return slide


def _concept_definition_slide(prs, term: dict):
    category = _str(term.get("category"))
    slide = _concept_base_slide(prs, 2, category, "Definition", accent=BLUE)
    one_liner = _str(term.get("one_liner"))
    explanation = _str(term.get("explanation"))

    _rect(slide, MARGIN, 1.72, CONTENT_W, 1.55, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.28, 1.92, CONTENT_W - 0.56, 0.28, "The short version", 12, True, INK)
    _text(slide, MARGIN + 0.28, 2.30, CONTENT_W - 0.56, 0.75,
          _clip(one_liner or "No one-line definition is listed for this term yet.", 230), 21, True, INK)

    _rect(slide, MARGIN, 3.55, CONTENT_W, 2.95, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN, 3.55, CONTENT_W, 0.15, INK, line=None, line_pt=0)
    _text(slide, MARGIN + 0.28, 3.84, CONTENT_W - 0.56, 0.30, "In plain English", 13, True, MUTED)
    _bullet_list(
        slide, MARGIN + 0.28, 4.28, CONTENT_W - 0.56, 2.0,
        _sentences(explanation) or ["A fuller explanation is not listed for this term yet."],
        size=16, gap=0.18,
    )
    return slide


def _concept_how_slide(prs, term: dict):
    category = _str(term.get("category"))
    slide = _concept_base_slide(prs, 3, category, "How it works")
    steps = _sentences(_str(term.get("explanation")), limit=4)
    if not steps:
        steps = ["Step-by-step notes are not listed for this term yet."]

    _rect(slide, MARGIN, 1.72, 7.95, 4.82, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN, 1.72, 7.95, 0.15, LIME, line=None, line_pt=0)
    _text(slide, MARGIN + 0.26, 1.98, 7.4, 0.30, "Step by step", 13, True, MUTED)
    y = 2.45
    for idx, step in enumerate(steps, start=1):
        _rect(slide, MARGIN + 0.26, y + 0.02, 0.46, 0.42, INK if idx % 2 else BLUE, line=INK, line_pt=1.5, rounded=True)
        _text(slide, MARGIN + 0.26, y + 0.08, 0.46, 0.28, f"{idx:02d}", 12, True, PAPER, PP_ALIGN.CENTER, MONO)
        _text(slide, MARGIN + 0.88, y - 0.02, 6.75, 0.92, _clip(step, 200), 14, False, INK)
        y += 1.0

    right_x = 8.88
    right_w = SLIDE_W - MARGIN - right_x
    _rect(slide, right_x, 1.72, right_w, 2.35, LIME, line=INK, line_pt=2, rounded=True)
    _rect(slide, right_x, 1.72, right_w, 0.15, INK, line=None, line_pt=0)
    _text(slide, right_x + 0.20, 2.00, right_w - 0.40, 0.28, "CORE IDEA", 11, True, MUTED)
    _text(slide, right_x + 0.20, 2.38, right_w - 0.40, 1.05,
          _clip(_str(term.get("one_liner")), 130) or "No one-line definition is listed.", 15, True, INK)
    _text(slide, right_x + 0.20, 3.55, right_w - 0.40, 0.35, "One sentence to remember.", 10, False, MUTED)

    related = term.get("related") if isinstance(term.get("related"), list) else []
    related_text = ", ".join(_str(r) for r in related[:4]) if related else "No related terms listed."
    _card(slide, right_x, 4.25, right_w, 2.29, "Connected concepts",
          _clip(related_text, 60) or "N/A",
          "Explore these next in the Concepts library.", accent=PAPER, value_size=13)
    return slide


def _concept_example_slide(prs, term: dict):
    category = _str(term.get("category"))
    slide = _concept_base_slide(prs, 4, category, "Worked example", accent=BLUE)
    example = _str(term.get("example"))
    lines = _sentences(example, limit=4) or ["No worked example is listed for this term yet."]

    _rect(slide, MARGIN, 1.72, CONTENT_W, 4.25, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN, 1.72, CONTENT_W, 0.55, INK, line=None, line_pt=0)
    _text(slide, MARGIN + 0.26, 1.84, CONTENT_W - 0.52, 0.30, "SEE IT WITH NUMBERS", 11, True, PAPER, font=MONO)
    _bullet_list(slide, MARGIN + 0.30, 2.58, CONTENT_W - 0.60, 3.05, lines, size=17, gap=0.22)

    _rect(slide, MARGIN, 6.15, CONTENT_W, 0.58, LIME, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.24, 6.28, CONTENT_W - 0.48, 0.32,
          "Illustrative example. Figures are for learning, not a recommendation.", 12, True, INK)
    return slide


def _concept_formula_slide(prs, term: dict):
    category = _str(term.get("category"))
    slide = _concept_base_slide(prs, 5, category, "Formula and pitfalls")
    formula = _str(term.get("formula"))
    mistake = _str(term.get("common_mistake"))

    _rect(slide, MARGIN, 1.72, 6.05, 4.75, PAPER, line=INK, line_pt=2, rounded=True)
    _rect(slide, MARGIN, 1.72, 6.05, 0.55, INK, line=None, line_pt=0)
    _text(slide, MARGIN + 0.24, 1.84, 5.6, 0.30, "THE FORMULA", 11, True, PAPER, font=MONO)
    _text(slide, MARGIN + 0.26, 2.62, 5.55, 2.55,
          _clip(formula, 220) or "No single formula applies to this concept.",
          19 if formula else 16, True, INK, font=MONO)
    _text(slide, MARGIN + 0.26, 5.55, 5.55, 0.65,
          "Formulas are tools, not truth on their own.", 11, False, MUTED)

    right_x = 6.98
    right_w = SLIDE_W - MARGIN - right_x
    _rect(slide, right_x, 1.72, right_w, 4.75, LIME, line=INK, line_pt=2, rounded=True)
    _rect(slide, right_x, 1.72, right_w, 0.55, BLUE, line=INK, line_pt=1.5)
    _text(slide, right_x + 0.24, 1.84, right_w - 0.48, 0.30, "COMMON MISTAKE", 11, True, PAPER, font=MONO)
    _bullet_list(
        slide, right_x + 0.26, 2.58, right_w - 0.52, 3.4,
        _sentences(mistake, limit=3) or ["No common mistake is listed for this term yet."],
        size=16, gap=0.20,
    )
    return slide


def _concept_quiz_slide(prs, term: dict):
    category = _str(term.get("category"))
    slide = _concept_base_slide(prs, 6, category, "Quick check", accent=BLUE)
    quiz = term.get("quiz") if isinstance(term.get("quiz"), list) else []
    first = quiz[0] if quiz and isinstance(quiz[0], dict) else {}
    question = _str(first.get("question"))
    options = first.get("options") if isinstance(first.get("options"), list) else []
    answer = first.get("answer")
    if not isinstance(answer, int) or isinstance(answer, bool) or not (0 <= answer < 4):
        answer = None

    _text(slide, MARGIN, 1.62, CONTENT_W, 0.28,
          "ANSWER REVEALED  /  TRY IT FIRST IN THE CONCEPTS QUIZ", 10.5, True, MUTED, font=MONO)
    _rect(slide, MARGIN, 2.00, CONTENT_W, 0.98, PAPER, line=INK, line_pt=2, rounded=True)
    _text(slide, MARGIN + 0.26, 2.20, CONTENT_W - 0.52, 0.65,
          _clip(question or "No quiz question is available for this term yet.", 200), 17, True, INK)

    option_y = 3.18
    for idx in range(4):
        label = _clip(_str(options[idx] if idx < len(options) else ""), 115) or f"Option {idx + 1}"
        is_answer = answer == idx
        _rect(
            slide, MARGIN, option_y, CONTENT_W, 0.58,
            LIME if is_answer else PAPER, line=INK, line_pt=2, rounded=True,
        )
        _rect(slide, MARGIN, option_y, 0.58, 0.58, INK if is_answer else BLUE, line=INK, line_pt=1.5)
        _text(slide, MARGIN, option_y + 0.14, 0.58, 0.28, chr(65 + idx), 13, True, PAPER, PP_ALIGN.CENTER, MONO)
        _text(slide, MARGIN + 0.78, option_y + 0.14, CONTENT_W - 1.6, 0.34, label, 13, is_answer, INK)
        if is_answer:
            _text(slide, SLIDE_W - MARGIN - 1.15, option_y + 0.14, 1.0, 0.30, "ANSWER", 10, True, INK, PP_ALIGN.RIGHT, MONO)
        option_y += 0.68

    _rect(slide, MARGIN, 6.00, CONTENT_W, 0.72, PAPER, line=INK, line_pt=2, rounded=True)
    explanation = _str(first.get("explanation"))
    _text(slide, MARGIN + 0.24, 6.12, CONTENT_W - 0.48, 0.48,
          _clip(explanation or "Open the Concepts quiz to practise this term.", 230), 12, False, INK)
    return slide


def build_concept_deck(term: dict) -> BytesIO:
    """Build the 6-slide FinLens concept deck and return a BytesIO seeked to 0."""
    term = term if isinstance(term, dict) else {}
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    _concept_title_slide(prs, term)
    _concept_definition_slide(prs, term)
    _concept_how_slide(prs, term)
    _concept_example_slide(prs, term)
    _concept_formula_slide(prs, term)
    _concept_quiz_slide(prs, term)

    out = BytesIO()
    prs.save(out)
    out.seek(0)
    return out
