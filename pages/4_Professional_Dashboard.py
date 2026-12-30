"""Professional Dashboard v2: understand a company in plain English."""

from __future__ import annotations

import html
import json
import re
from io import BytesIO

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from core.ai import company_ai_summary
from core.market import company_snapshot, load_price_history
from core.metrics import (
    build_at_a_glance,
    plain_company_summary,
    three_things_to_know,
    valuation_note,
)
from ui.components import (
    nav_pages,
    render_chip,
    render_empty_state,
    render_footer,
    render_hero,
    render_nav,
    render_section_header,
    render_stat_card,
)
from ui.theme import COLORS, FONT_STACK, inject_theme

inject_theme()

_PERIODS = {"1M": "1mo", "6M": "6mo", "1Y": "1y", "5Y": "5y"}
_INK = COLORS["ink"]
_BLUE = COLORS["blue"]
_LIME = COLORS["lime"]
_PAPER = COLORS["paper"]
_MUTED = COLORS["muted"]
_UP = "#1B8A3D"
_DOWN = "#D93A3A"


# -------------------- shared exports (kept working) --------------------
def create_excel(df, ticker):
    """Return an .xlsx BytesIO of the price table."""
    buffer = BytesIO()
    frame = df if isinstance(df, pd.DataFrame) and not df.empty else pd.DataFrame(
        {"Note": [f"No price rows returned for {ticker}."]}
    )
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Stock Data")
    buffer.seek(0)
    return buffer


def create_pdf(ticker, df, ai_text):
    """Return a simple .pdf BytesIO report with price stats and the summary."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = [Paragraph(f"Stock Report: {html.escape(str(ticker))}", styles["Title"]), Spacer(1, 12)]

    latest_close, avg_volume = "N/A", "N/A"
    if isinstance(df, pd.DataFrame) and not df.empty and "Close" in df.columns:
        try:
            latest_close = f"{float(df['Close'].dropna().iloc[-1]):.2f}"
        except (IndexError, TypeError, ValueError):
            pass
        if "Volume" in df.columns:
            try:
                avg_volume = f"{float(df['Volume'].dropna().mean()):,.0f}"
            except (TypeError, ValueError):
                pass

    stats = [
        ["Metric", "Value"],
        ["Latest Close", latest_close],
        ["Average Volume", avg_volume],
    ]
    table = Table(stats)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(_INK)),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ]
        )
    )
    story.extend([table, Spacer(1, 24), Paragraph("Summary", styles["Heading2"])])
    summary = " ".join(_summary_lines(ai_text, 4))
    story.append(Paragraph(html.escape(summary or "No summary available."), styles["Normal"]))
    doc.build(story)
    buffer.seek(0)
    return buffer


def rule_based_summary(ticker, df):
    """Plain price-data summary used as a last-resort fallback."""
    if not isinstance(df, pd.DataFrame) or "Close" not in df.columns:
        return "Not enough price data to build a summary."
    close = pd.to_numeric(df["Close"], errors="coerce").dropna()
    if close.empty:
        return "Not enough price data to build a summary."
    start, end = float(close.iloc[0]), float(close.iloc[-1])
    pct = (end - start) / start * 100 if start else 0.0
    direction = "gained" if pct >= 0 else "lost"
    return (
        f"{ticker} {direction} {abs(pct):.1f}% over the last {len(close)} trading days, "
        f"moving from {start:.2f} to {end:.2f}. "
        "That describes past price movement, not what happens next."
    )


@st.cache_data(ttl=86400, show_spinner=False)
def get_ai_summary(ticker: str, facts_json: str = "") -> tuple[str, bool]:
    """Legacy export helper: try Gemini via core.ai, fall back to rule-based text."""
    try:
        text = str(company_ai_summary(ticker, facts_json or "{}") or "").strip()
        if text:
            return text, True
    except Exception:
        pass
    return "", False


@st.cache_data(ttl=86400, show_spinner=False)
def _cached_company_ai_summary(ticker: str, facts_json: str) -> str:
    """Cache AI text per ticker + facts so widget reruns do not burn quota."""
    try:
        return str(company_ai_summary(ticker, facts_json) or "").strip()
    except Exception:
        return ""


# -------------------- text and number helpers --------------------
def _safe(value, default=""):
    if value is None:
        return default
    try:
        if isinstance(value, float) and value != value:
            return default
    except (TypeError, ValueError):
        pass
    text = str(value).strip()
    return text if text and text.lower() not in ("nan", "none") else default


def _fmt_price(value):
    try:
        return f"${float(value):,.2f}"
    except (TypeError, ValueError):
        return "N/A"


def _fmt_pct(value):
    """Format a percent-point number (e.g. 0.52 -> +0.52%, -1.2 -> -1.2%)."""
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "N/A"
    return f"{num:+.2f}%" if abs(num) < 1 else f"{num:+.1f}%"


def _fmt_cap(value):
    try:
        num = float(value)
    except (TypeError, ValueError):
        return "N/A"
    for scale, suffix in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(num) >= scale:
            return f"${num / scale:.2f}{suffix}"
    return f"${num:,.0f}"


def _summary_lines(text, limit=3):
    lines = []
    for raw in str(text or "").splitlines():
        for sentence in re.split(r"(?<=[.!?])\s+", raw.strip()):
            clean = sentence.strip(" -*\t")
            if clean:
                lines.append(clean)
    return lines[:limit]


def _two_plain_lines(summary, ticker, sector):
    """Condense a long Yahoo description into two plain lines."""
    text = " ".join(_safe(summary).split())
    if not text:
        return [
            f"{ticker} is a listed company" + (f" in {sector}." if sector else "."),
            "Yahoo Finance did not provide a longer business description.",
        ]
    sentences = re.split(r"(?<=[.!?])\s+", text)
    first = sentences[0] if sentences else text
    rest = " ".join(sentences[1:3]) if len(sentences) > 1 else ""
    if len(first) > 190:
        first = first[:189].rsplit(" ", 1)[0].rstrip(" ,;") + "."
    if rest:
        if len(rest) > 190:
            rest = rest[:189].rsplit(" ", 1)[0].rstrip(" ,;") + "."
        return [first, rest]
    second = (
        f"{ticker} sits in the {sector} sector. The numbers below show its scale and recent performance."
        if sector
        else "The numbers below show its scale and recent performance."
    )
    return [first, second]


def _period_change_note(df, ticker, period):
    if not isinstance(df, pd.DataFrame) or "Close" not in df.columns:
        return "Price history is not available for this period."
    close = pd.to_numeric(df["Close"], errors="coerce").dropna()
    if len(close) < 2:
        return "Not enough price points to compare the start and end of this period."
    start, end = float(close.iloc[0]), float(close.iloc[-1])
    pct = (end - start) / start * 100 if start else 0.0
    direction = "up" if pct >= 0 else "down"
    return (
        f"Over {period}, {ticker} moved {direction} {abs(pct):.1f}% from {_fmt_price(start)} "
        f"to {_fmt_price(end)}. That is past movement, not a forecast."
    )


# -------------------- charts --------------------
def _chart_layout(fig, height=370):
    fig.update_layout(
        paper_bgcolor=_PAPER,
        plot_bgcolor=_PAPER,
        font=dict(family=FONT_STACK, color=_INK, size=12),
        margin=dict(l=12, r=12, t=16, b=12),
        height=height,
        hovermode="x unified",
    )
    fig.update_xaxes(
        showgrid=False,
        zeroline=False,
        linecolor=_INK,
        linewidth=1.5,
        rangeslider=dict(visible=False),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor="#E4E1D6",
        zeroline=False,
        linecolor=_INK,
        linewidth=1.5,
        tickprefix="$",
    )


def area_chart(df, ticker):
    """Clean themed area chart of closing prices."""
    fig = go.Figure()
    frame = df.dropna(subset=["Close"]) if isinstance(df, pd.DataFrame) and "Close" in df.columns else pd.DataFrame()
    if frame.empty:
        return fig
    fig.add_trace(
        go.Scatter(
            x=frame["Date"],
            y=frame["Close"],
            mode="lines",
            name="Close",
            line=dict(color=_INK, width=2.4),
            fill="tozeroy",
            fillcolor="rgba(43, 78, 255, 0.14)",
            hovertemplate="%{y:$,.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=[frame["Date"].iloc[-1]],
            y=[frame["Close"].iloc[-1]],
            mode="markers",
            name="Latest",
            marker=dict(color=_LIME, size=11, line=dict(color=_INK, width=2)),
            showlegend=False,
        )
    )
    _chart_layout(fig)
    return fig


def candlestick_chart(df, ticker):
    """Optional OHLC candlestick view, US convention: up = green, down = red."""
    fig = go.Figure()
    if not isinstance(df, pd.DataFrame) or df.empty:
        return fig
    needed = {"Date", "Open", "High", "Low", "Close"}
    if not needed.issubset(df.columns):
        return fig
    fig.add_trace(
        go.Candlestick(
            x=df["Date"],
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="OHLC",
            increasing=dict(line=dict(color=_UP, width=1.5), fillcolor=_LIME),
            decreasing=dict(line=dict(color=_DOWN, width=1.5), fillcolor=_DOWN),
        )
    )
    _chart_layout(fig)
    return fig


def price_chart(df, ticker):
    """Default price view (area chart)."""
    return area_chart(df, ticker)


# -------------------- page --------------------
def _render_stat_grid(items, columns=4):
    for start in range(0, len(items), columns):
        cols = st.columns(columns)
        for col, item in zip(cols, items[start : start + columns]):
            with col:
                st.markdown(
                    render_stat_card(
                        _safe(item.get("label"), "Metric"),
                        _safe(item.get("value"), "N/A"),
                        _safe(item.get("hint")),
                    ),
                    unsafe_allow_html=True,
                )


def main() -> None:
    render_nav()

    ticker = _safe(st.session_state.get("selected_ticker"))
    if not ticker:
        render_empty_state(
            "No company picked yet",
            "Search for a company on Home to see its numbers, plain-English summary, and exports.",
            phase="Companies",
        )
        st.page_link(nav_pages()["home"], label="Go to Home")
        render_footer()
        return

    snapshot = company_snapshot(ticker) or {}
    if not snapshot.get("available"):
        render_empty_state(
            f"No data found for {ticker}",
            "Yahoo Finance did not return company or price data for this ticker. Try another company.",
            phase="Companies",
        )
        st.page_link(nav_pages()["home"], label="Go to Home")
        render_footer()
        return

    info = snapshot.get("info") if isinstance(snapshot.get("info"), dict) else {}
    history = snapshot.get("history") if isinstance(snapshot.get("history"), pd.DataFrame) else pd.DataFrame()
    name = _safe(snapshot.get("name")) or _safe(st.session_state.get("selected_company_name")) or ticker
    sector = _safe(snapshot.get("sector"))
    industry = _safe(snapshot.get("industry"))
    price = snapshot.get("price")
    change_pct = snapshot.get("change_pct")
    market_cap = snapshot.get("market_cap")

    render_hero(name, f"{ticker}  /  {sector or 'Company'}" + (f"  /  {industry}" if industry else ""))
    chips = render_chip(ticker, "lime")
    if sector:
        chips += render_chip(sector, "paper")
    if industry:
        chips += render_chip(industry, "paper")
    st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)

    price_note = (
        f"Last close was {_fmt_price(price)}, {_fmt_pct(change_pct)} on the day."
        if price is not None and change_pct is not None
        else "Latest closing price from Yahoo Finance."
    )
    cap_note = (
        f"Total market value is about {_fmt_cap(market_cap)}."
        if market_cap is not None
        else "Not reported by Yahoo Finance."
    )
    _render_stat_grid(
        [
            {"label": "Price", "value": _fmt_price(price), "hint": price_note},
            {"label": "Daily change", "value": _fmt_pct(change_pct), "hint": "How the price moved in the latest session."},
            {"label": "Market cap", "value": _fmt_cap(market_cap), "hint": cap_note},
            {"label": "Currency", "value": _safe(snapshot.get("currency"), "N/A"), "hint": "The currency used for prices and reported figures."},
        ]
    )

    render_section_header("What this company does", "Two plain lines from the company description.")
    about_lines = _two_plain_lines(snapshot.get("summary") or info.get("longBusinessSummary"), ticker, sector)
    about_html = "".join(f"<p class=\"fl-card-body\" style=\"margin-bottom:0.45rem;\">{html.escape(line)}</p>" for line in about_lines)
    st.markdown(f'<div class="fl-card fl-card-shadow">{about_html}</div>', unsafe_allow_html=True)

    render_section_header("Price movement", "Pick a period. Read the so-what line under the chart.")
    period = st.radio("Period", list(_PERIODS.keys()), horizontal=True, index=2, key="dashboard_period")
    chart_style = st.radio("Chart style", ["Area", "Candlestick"], horizontal=True, index=0, key="dashboard_chart_style")
    df = load_price_history(ticker, period)
    if df is None or df.empty:
        df = history
    if isinstance(df, pd.DataFrame) and not df.empty:
        fig = candlestick_chart(df, ticker) if chart_style == "Candlestick" else area_chart(df, ticker)
        st.plotly_chart(fig, width="stretch", key=f"dashboard_chart_{period}_{chart_style}")
        st.caption(_period_change_note(df, ticker, period))
    else:
        render_empty_state(
            "No price history for this period",
            "Yahoo Finance did not return daily prices. Try another period or company.",
        )

    metrics = build_at_a_glance(info, history if not history.empty else df)
    if not isinstance(metrics, list):
        metrics = []
    render_section_header("At a glance", "Every number with a plain label and what it means.")
    if metrics:
        _render_stat_grid(metrics, columns=4)
    else:
        st.caption("Key ratios are not reported by Yahoo Finance for this company.")

    facts = {
        "ticker": ticker,
        "name": name,
        "sector": sector,
        "industry": industry,
        "price": _safe(price, "N/A"),
        "change_pct": _safe(change_pct, "N/A"),
        "market_cap": _fmt_cap(market_cap),
        "about": about_lines,
        "valuation": valuation_note(info),
        "metrics": [
            {"label": m.get("label"), "value": m.get("value"), "hint": m.get("hint")}
            for m in metrics
        ],
    }
    facts_json = json.dumps(facts, sort_keys=True, default=str)
    ai_text = _cached_company_ai_summary(ticker, facts_json)
    is_rule_based = not bool(ai_text)
    if is_rule_based:
        three = three_things_to_know(info, history if not history.empty else df, metrics)
        summary_text = " ".join(three) if three else plain_company_summary(info, history, metrics)
    else:
        three = _summary_lines(ai_text, 3)
        summary_text = " ".join(three) or plain_company_summary(info, history, metrics)

    render_section_header("Three things to know", "The short version before you look closer.")
    if is_rule_based:
        st.caption("Rule-based summary from Yahoo Finance figures. No AI summary was used.")
    if three:
        cols = st.columns(min(3, len(three)))
        for idx, (col, line) in enumerate(zip(cols, three), start=1):
            with col:
                st.markdown(
                    '<div class="fl-card fl-card-shadow">'
                    + render_chip(f"{idx}", "lime")
                    + f'<p class="fl-card-body" style="margin-top:0.65rem;">{html.escape(line)}</p>'
                    + "</div>",
                    unsafe_allow_html=True,
                )

    render_section_header("Valuation", "What the price looks like against earnings.")
    note = valuation_note(info)
    st.markdown(f'<div class="fl-note">{html.escape(note)}</div>', unsafe_allow_html=True)

    render_section_header("Next step", "Take these numbers into a downloadable deck.")
    if st.button("Download company PPT", key="dashboard_to_ppt", type="primary"):
        st.session_state["selected_ticker"] = ticker
        st.session_state["selected_company_name"] = name
        try:
            st.switch_page("pages/2_PPT_Generator.py")
        except Exception:
            st.page_link(nav_pages()["ppt"], label="Open PPT Generator")

    render_section_header("Export data", "Download the prices or a plain-text report.")
    export_df = df if isinstance(df, pd.DataFrame) and not df.empty else history
    st.download_button(
        "Download Excel",
        data=create_excel(export_df, ticker),
        file_name=f"{ticker}_data.xlsx",
        key="dashboard_excel",
    )
    st.download_button(
        "Download PDF",
        data=create_pdf(ticker, export_df, summary_text),
        file_name=f"{ticker}_report.pdf",
        key="dashboard_pdf",
    )
    render_footer()


if __name__ == "__main__":
    main()
