import subprocess
from io import BytesIO
from xml.sax.saxutils import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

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
from ui.theme import inject_theme

inject_theme()


# -------------------- DATA FETCH --------------------
def load_data(ticker):
    try:
        df = yf.download(ticker, period="1y", interval="1d")
        if df.empty:
            return pd.DataFrame()
        # yfinance returns MultiIndex columns (Price, Ticker); flatten them
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.reset_index()
        return df
    except Exception:
        return pd.DataFrame()


# -------------------- PLOTS --------------------
def price_chart(df, ticker):
    fig = go.Figure()

    # OHLC chart
    fig.add_trace(go.Candlestick(
        x=df['Date'], open=df['Open'], high=df['High'],
        low=df['Low'], close=df['Close'], name="OHLC"
    ))

    # 200-day MA (needs more than 200 trading days of data)
    if len(df) > 200:
        ma200 = df['Close'].rolling(200).mean()
        fig.add_trace(go.Scatter(
            x=df['Date'], y=ma200, mode='lines',
            name="200 MA", line=dict(color="blue")
        ))

    fig.update_layout(title=f"{ticker} Price Movement", xaxis_title="Date", yaxis_title="Price")
    return fig


def volume_chart(df, ticker):
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df['Date'], y=df['Volume'], name="Volume", marker_color="orange"))
    fig.update_layout(title=f"{ticker} Volume Trends", xaxis_title="Date", yaxis_title="Volume")
    return fig


# -------------------- EXPORTS --------------------
def create_excel(df, ticker):
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Stock Data")
    buffer.seek(0)
    return buffer


def create_pdf(ticker, df, ai_text):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"Stock Report: {escape(str(ticker))}", styles["Title"]))
    story.append(Spacer(1, 12))

    # Safe stats
    try:
        latest_close = f"{float(df['Close'].iloc[-1]):.2f}"
    except Exception:
        latest_close = "N/A"

    try:
        avg_volume = f"{float(df['Volume'].mean()):,.0f}"
    except Exception:
        avg_volume = "N/A"

    stats = [
        ["Metric", "Value"],
        ["Latest Close", latest_close],
        ["Average Volume", avg_volume],
    ]

    table = Table(stats)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 1, colors.black)
    ]))

    story.append(table)
    story.append(Spacer(1, 24))
    story.append(Paragraph("AI Summary:", styles["Heading2"]))
    story.append(Paragraph(escape(ai_text), styles["Normal"]))

    doc.build(story)
    buffer.seek(0)
    return buffer


# -------------------- AI SUMMARY --------------------
def rule_based_summary(ticker, df):
    """Plain summary built from the price data, used when Ollama is unavailable."""
    close = df["Close"].dropna()
    if close.empty:
        return "Not enough price data to build a summary."
    start = float(close.iloc[0])
    end = float(close.iloc[-1])
    pct = (end - start) / start * 100 if start else 0.0
    high = float(close.max())
    low = float(close.min())
    avg_volume = float(df["Volume"].mean())
    direction = "gained" if pct >= 0 else "lost"
    return (
        f"{ticker} {direction} {abs(pct):.1f}% over the last {len(close)} trading days, "
        f"moving from {start:.2f} to {end:.2f}. The highest close was {high:.2f} and the lowest was {low:.2f}. "
        f"Average daily volume was about {avg_volume / 1_000_000:.1f} million shares."
    )


def get_ai_summary(ticker, df):
    """Try a local Ollama model first, fall back to a rule-based summary."""
    prompt = f"Summarize stock performance for {ticker} in 3-4 sentences."
    try:
        subprocess.run(["ollama", "--version"], check=True, capture_output=True, timeout=10)
        result = subprocess.run(
            ["ollama", "run", "llama3"],
            input=prompt.encode("utf-8"),
            capture_output=True,
            timeout=120,
        )
        text = result.stdout.decode("utf-8", errors="ignore").strip()
        if text:
            return text, True
    except Exception:
        pass
    return rule_based_summary(ticker, df), False


# -------------------- THEMED STATS --------------------
def _stat_cards(df, ticker):
    close = df["Close"].dropna()
    if close.empty:
        return
    start = float(close.iloc[0])
    end = float(close.iloc[-1])
    high = float(close.max())
    low = float(close.min())
    pct = (end - start) / start * 100 if start else 0.0
    avg_volume = float(df["Volume"].mean())
    from_high = ((high - end) / high * 100) if high else 0.0
    below_high = (
        f"Sits {from_high:.1f}% below its 1-year high of ${high:.2f}."
        if from_high >= 0.05
        else "At its 1-year high."
    )
    direction = "gained" if pct >= 0 else "lost"
    change_hint = f"{ticker} {direction} {abs(pct):.1f}% over the last {len(close)} trading days."
    cards = [
        render_stat_card(
            "Latest close",
            f"${end:.2f}",
            "The last price this stock closed at.",
        ),
        render_stat_card("1-year change", f"{pct:+.1f}%", change_hint),
        render_stat_card(
            "Average daily volume",
            f"{avg_volume / 1_000_000:.1f}M",
            f"About {avg_volume / 1_000_000:.1f} million shares trade each day on average.",
        ),
        render_stat_card(
            "52-week position",
            f"${low:.2f} - ${high:.2f}",
            below_high,
        ),
    ]
    cols = st.columns(4)
    for col, card in zip(cols, cards):
        with col:
            st.markdown(card, unsafe_allow_html=True)


# -------------------- MAIN APP --------------------
def main():
    render_nav()

    ticker = st.session_state.get("selected_ticker", "")
    if not ticker:
        render_empty_state(
            "No company picked yet",
            "Search for a company on Home to see its price history, plain-English summary, and exports.",
            phase="Companies",
        )
        st.page_link(nav_pages()["home"], label="Go to Home")
        render_footer()
        return

    ticker = str(ticker)
    company_name = str(st.session_state.get("selected_company_name", "") or "")
    heading = company_name or ticker
    subtitle = (
        f"{ticker} · {company_name} · One year of price history"
        if company_name
        else f"{ticker} · One year of price history"
    )
    render_hero(heading, subtitle)
    chips = render_chip(ticker, "lime")
    if company_name:
        chips += render_chip(company_name, "paper")
    st.markdown(f"<div>{chips}</div>", unsafe_allow_html=True)

    df = load_data(ticker)

    if df.empty:
        render_empty_state(
            f"No data found for {ticker}",
            "Yahoo Finance did not return price data for this ticker. Try another company.",
            phase="Companies",
        )
        render_footer()
        return

    _stat_cards(df, ticker)

    render_section_header("Price movement", "Daily highs, lows, opens, and closes with a 200-day average.")
    st.plotly_chart(price_chart(df, ticker), width="stretch")
    render_section_header("Volume", "How many shares changed hands each day.")
    st.plotly_chart(volume_chart(df, ticker), width="stretch")

    ai_text, is_ai = get_ai_summary(ticker, df)
    render_section_header("Three things to know", "What the last year of price data says.")
    if not is_ai:
        st.caption("Ollama (llama3) is not available here, so this summary is built from the price data.")
    st.write(ai_text)

    render_section_header("Export data", "Download the underlying prices or a plain-text report.")
    excel_buffer = create_excel(df, ticker)
    st.download_button("Download Excel", data=excel_buffer, file_name=f"{ticker}_data.xlsx")

    pdf_buffer = create_pdf(ticker, df, ai_text)
    st.download_button("Download PDF", data=pdf_buffer, file_name=f"{ticker}_report.pdf")
    render_footer()


if __name__ == "__main__":
    main()
