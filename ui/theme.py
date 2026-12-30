"""FinLens AI design tokens and Streamlit theme injection.

Apple-like clarity plus playful neo-brutalist styling.
Call inject_theme() at the top of every page. It is safe to call repeatedly.
"""

import streamlit as st

COLORS = {
    "canvas": "#F6F4ED",
    "ink": "#111111",
    "paper": "#FFFFFF",
    "lime": "#C7FF3D",
    "blue": "#2B4EFF",
    "muted": "#5A5A55",
    "line": "#111111",
}

FONT_STACK = (
    "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
    "Helvetica, Arial, sans-serif"
)
MONO_STACK = (
    "'SF Mono', 'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace"
)

_THEME_CSS = """
<style>
:root {
  --fl-canvas: #F6F4ED;
  --fl-ink: #111111;
  --fl-paper: #FFFFFF;
  --fl-lime: #C7FF3D;
  --fl-blue: #2B4EFF;
  --fl-muted: #5A5A55;
  --fl-line: #111111;
  --fl-border: 2px solid var(--fl-ink);
  --fl-border-thick: 3px solid var(--fl-ink);
  --fl-shadow: 5px 5px 0 var(--fl-ink);
  --fl-shadow-sm: 4px 4px 0 var(--fl-ink);
  --fl-radius: 18px;
  --fl-radius-lg: 22px;
}

/* Hide default Streamlit chrome */
#MainMenu, footer, [data-testid="stDeployButton"],
header, [data-testid="stHeader"], [data-testid="stToolbar"] {
  display: none !important;
}

html, body, [data-testid="stAppViewContainer"],
[data-testid="stAppViewContainer"] > .main,
[data-testid="stApp"] {
  background: var(--fl-canvas) !important;
  color: var(--fl-ink);
  font-family: """ + FONT_STACK + """ !important;
}

.block-container {
  max-width: 1200px !important;
  padding-top: 1.4rem !important;
  padding-bottom: 3.5rem !important;
}

h1, h2, h3, h4, h5, h6 {
  color: var(--fl-ink) !important;
  font-family: """ + FONT_STACK + """ !important;
  letter-spacing: -0.02em;
}

p, label, span, div {
  font-family: """ + FONT_STACK + """;
}

a, [data-testid="stMarkdownContainer"] a {
  color: var(--fl-blue) !important;
  text-decoration: underline;
  text-underline-offset: 3px;
}

/* ---------- Hero and sections ---------- */
.fl-hero {
  padding: 0.8rem 0 1.8rem 0;
}
.fl-title {
  font-size: clamp(2.5rem, 6vw, 4.2rem) !important;
  font-weight: 800 !important;
  letter-spacing: -0.035em !important;
  line-height: 1.03 !important;
  margin: 0 0 0.65rem 0 !important;
  color: var(--fl-ink) !important;
}
.fl-subtitle {
  font-size: clamp(1.02rem, 2vw, 1.3rem) !important;
  line-height: 1.45 !important;
  color: var(--fl-muted) !important;
  max-width: 660px;
  margin: 0 !important;
  font-weight: 450 !important;
}
.fl-section {
  margin: 2.6rem 0 1.1rem 0;
}
.fl-section-title {
  font-size: 1.65rem !important;
  font-weight: 780 !important;
  letter-spacing: -0.025em !important;
  line-height: 1.15 !important;
  margin: 0 !important;
}
.fl-section-subtitle {
  margin: 0.35rem 0 0 0 !important;
  color: var(--fl-muted) !important;
  font-size: 0.98rem !important;
}

/* ---------- Doors, cards, chips ---------- */
.fl-door {
  border: var(--fl-border-thick);
  border-radius: var(--fl-radius-lg);
  box-shadow: var(--fl-shadow);
  padding: 1.35rem 1.4rem 1.25rem 1.4rem;
  background: var(--fl-paper);
  color: var(--fl-ink);
  margin-bottom: 0.9rem;
}
.fl-door-lime {
  background: var(--fl-lime);
}
.fl-door-blue {
  background: var(--fl-blue);
  color: var(--fl-paper);
}
.fl-door-title {
  font-size: 1.75rem !important;
  font-weight: 800 !important;
  letter-spacing: -0.03em !important;
  line-height: 1.1 !important;
  margin: 0.75rem 0 0.45rem 0 !important;
}
.fl-door-blue .fl-door-title {
  color: var(--fl-paper) !important;
}
.fl-door-description {
  margin: 0 !important;
  font-size: 0.98rem !important;
  line-height: 1.5 !important;
  color: var(--fl-ink);
}
.fl-door-blue .fl-door-description {
  color: var(--fl-paper);
}

.fl-card {
  background: var(--fl-paper);
  border: var(--fl-border);
  border-radius: var(--fl-radius);
  padding: 1.15rem 1.25rem;
}
.fl-card-shadow {
  box-shadow: var(--fl-shadow-sm);
}
.fl-card-title {
  font-size: 1.2rem !important;
  font-weight: 760 !important;
  letter-spacing: -0.02em !important;
  margin: 0 0 0.4rem 0 !important;
}
.fl-card-body {
  margin: 0 !important;
  font-size: 0.95rem !important;
  line-height: 1.5 !important;
  color: var(--fl-ink) !important;
}

.fl-kicker {
  display: inline-block;
  background: var(--fl-ink);
  color: var(--fl-paper);
  border: 2px solid var(--fl-ink);
  border-radius: 999px;
  padding: 0.2rem 0.65rem;
  font-size: 0.78rem;
  font-weight: 700;
  line-height: 1.2;
}
.fl-door-blue .fl-kicker {
  background: var(--fl-paper);
  color: var(--fl-ink);
  border-color: var(--fl-paper);
}

.fl-tag {
  display: inline-block;
  font-family: """ + MONO_STACK + """ !important;
  font-size: 0.78rem;
  font-weight: 650;
  background: var(--fl-paper);
  color: var(--fl-ink);
  border: 2px solid var(--fl-ink);
  border-radius: 999px;
  padding: 0.16rem 0.6rem;
  white-space: nowrap;
}
.fl-door-blue .fl-tag {
  background: var(--fl-lime);
}

.fl-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  border: 2px solid var(--fl-ink);
  border-radius: 999px;
  padding: 0.22rem 0.7rem;
  font-size: 0.82rem;
  font-weight: 680;
  line-height: 1.25;
  margin: 0 0.35rem 0.35rem 0;
}
.fl-chip-ink { background: var(--fl-ink); color: var(--fl-paper); }
.fl-chip-lime { background: var(--fl-lime); color: var(--fl-ink); }
.fl-chip-blue { background: var(--fl-blue); color: var(--fl-paper); }
.fl-chip-paper { background: var(--fl-paper); color: var(--fl-ink); }

.fl-stat {
  background: var(--fl-paper);
  border: var(--fl-border);
  border-radius: var(--fl-radius);
  box-shadow: var(--fl-shadow-sm);
  padding: 0.95rem 1.05rem;
}
.fl-stat-label {
  font-size: 0.82rem;
  font-weight: 650;
  color: var(--fl-muted);
  margin: 0 0 0.3rem 0;
}
.fl-stat-value {
  font-family: """ + MONO_STACK + """ !important;
  font-size: 1.55rem;
  font-weight: 750;
  letter-spacing: -0.02em;
  color: var(--fl-ink);
  margin: 0 0 0.3rem 0;
  line-height: 1.15;
}
.fl-stat-hint {
  font-size: 0.84rem;
  line-height: 1.4;
  color: var(--fl-muted);
  margin: 0;
}

.fl-grid-2, .fl-grid-3 {
  display: grid;
  gap: 1rem;
  margin: 0.75rem 0;
}
.fl-grid-2 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.fl-grid-3 { grid-template-columns: repeat(3, minmax(0, 1fr)); }

.fl-muted { color: var(--fl-muted) !important; }
.fl-quiet {
  font-size: 0.88rem !important;
  color: var(--fl-muted) !important;
  line-height: 1.45 !important;
  margin: 0.3rem 0 !important;
}
.fl-note {
  background: var(--fl-paper);
  border: var(--fl-border);
  border-radius: 14px;
  padding: 0.85rem 1rem;
  font-size: 0.92rem;
  line-height: 1.5;
}
.fl-note-mono {
  font-family: """ + MONO_STACK + """ !important;
  font-size: 0.95rem;
}

.fl-empty {
  background: var(--fl-paper);
  border: var(--fl-border-thick);
  border-radius: var(--fl-radius-lg);
  box-shadow: var(--fl-shadow);
  padding: 1.6rem 1.7rem;
  margin: 1rem 0;
}
.fl-empty-title {
  font-size: 1.35rem !important;
  font-weight: 780 !important;
  letter-spacing: -0.025em !important;
  margin: 0.4rem 0 0.45rem 0 !important;
}
.fl-empty-message {
  font-size: 0.98rem !important;
  line-height: 1.5 !important;
  color: var(--fl-muted) !important;
  margin: 0 !important;
  max-width: 620px;
}

.fl-footer {
  margin-top: 3rem;
  padding: 0.8rem 0 0.5rem 0;
  font-size: 0.84rem;
  color: var(--fl-muted);
}

/* ---------- Video cards ---------- */
.fl-video-card {
  background: var(--fl-paper);
  border: var(--fl-border-thick);
  border-radius: var(--fl-radius);
  box-shadow: var(--fl-shadow);
  overflow: hidden;
  margin-bottom: 1rem;
}
.fl-video-frame {
  aspect-ratio: 9 / 16;
  max-height: 480px;
  width: 100%;
  background: var(--fl-ink);
  border-bottom: var(--fl-border);
}
.fl-video-frame iframe {
  width: 100%;
  height: 100%;
  border: 0;
  display: block;
}
.fl-video-placeholder {
  width: 100%;
  height: 100%;
  background: var(--fl-lime);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  padding: 1.4rem;
  box-sizing: border-box;
}
.fl-video-placeholder-title {
  font-size: 1.15rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.2;
  margin: 0.7rem 0 0.4rem 0;
}
.fl-video-placeholder-note {
  font-size: 0.85rem;
  line-height: 1.4;
  margin: 0;
}
.fl-video-meta {
  padding: 0.9rem 1rem 1rem 1rem;
}
.fl-video-title {
  font-size: 1.02rem;
  font-weight: 740;
  letter-spacing: -0.015em;
  margin: 0 0 0.35rem 0;
}
.fl-video-date {
  font-family: """ + MONO_STACK + """ !important;
  font-size: 0.78rem;
  color: var(--fl-muted);
  margin: 0;
}

/* ---------- Term cards ---------- */
.fl-term-card {
  background: var(--fl-paper);
  border: var(--fl-border);
  border-radius: var(--fl-radius);
  box-shadow: var(--fl-shadow-sm);
  padding: 1rem 1.1rem;
  margin-bottom: 0.9rem;
}
.fl-term-name {
  font-size: 1.22rem;
  font-weight: 790;
  letter-spacing: -0.025em;
  margin: 0.45rem 0 0.35rem 0;
}
.fl-term-oneliner {
  font-size: 0.93rem;
  line-height: 1.45;
  color: var(--fl-muted);
  margin: 0;
}

/* ---------- Streamlit widgets ---------- */
div.stButton > button,
div.stDownloadButton > button,
div[data-testid="stDownloadButton"] > button,
div.stFormSubmitButton > button {
  background: var(--fl-paper) !important;
  color: var(--fl-ink) !important;
  border: 2px solid var(--fl-ink) !important;
  border-radius: 14px !important;
  box-shadow: var(--fl-shadow-sm) !important;
  padding: 0.5rem 0.95rem !important;
  font-size: 0.94rem !important;
  font-weight: 700 !important;
  min-height: 42px;
  width: auto;
  transition: transform 0.12s ease, box-shadow 0.12s ease;
}
div.stButton > button:hover,
div.stDownloadButton > button:hover,
div[data-testid="stDownloadButton"] > button:hover,
div.stFormSubmitButton > button:hover {
  background: var(--fl-lime) !important;
  color: var(--fl-ink) !important;
  transform: translate(2px, 2px);
  box-shadow: 2px 2px 0 var(--fl-ink) !important;
}
div.stButton > button[kind="primary"],
div.stDownloadButton > button[kind="primary"] {
  background: var(--fl-ink) !important;
  color: var(--fl-paper) !important;
}
div.stButton > button[kind="primary"]:hover {
  background: var(--fl-blue) !important;
  color: var(--fl-paper) !important;
}
div.stButton > button:disabled,
div.stDownloadButton > button:disabled {
  opacity: 0.55;
  box-shadow: none !important;
  transform: none !important;
}

div[data-baseweb="input"] > div,
div[data-baseweb="select"] > div {
  background: var(--fl-paper) !important;
  border: 2px solid var(--fl-ink) !important;
  border-radius: 14px !important;
  box-shadow: var(--fl-shadow-sm) !important;
  min-height: 46px;
}
div[data-baseweb="input"] > div:focus-within,
div[data-baseweb="select"] > div:focus-within {
  box-shadow: 4px 4px 0 var(--fl-blue) !important;
}
input, textarea {
  color: var(--fl-ink) !important;
  font-size: 1rem !important;
}
input::placeholder {
  color: var(--fl-muted) !important;
  opacity: 0.85;
}
label[data-testid="stWidgetLabel"] p {
  font-size: 0.92rem !important;
  font-weight: 700 !important;
  color: var(--fl-ink) !important;
}
div[data-testid="stCaptionContainer"], .stCaption {
  color: var(--fl-muted) !important;
  font-size: 0.85rem !important;
}
div[data-baseweb="notification"] {
  background: var(--fl-paper) !important;
  color: var(--fl-ink) !important;
  border: 2px solid var(--fl-ink) !important;
  border-radius: 14px !important;
  box-shadow: var(--fl-shadow-sm) !important;
}
div[data-testid="stVerticalBlock"] > div:has(> div[data-testid="stHorizontalBlock"]) {
  gap: 0.6rem;
}
hr { border: 0; }

/* Compact top nav */
.fl-nav-label {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--fl-ink);
  margin: 0 0 0.35rem 0;
}

@media (max-width: 760px) {
  .fl-grid-2, .fl-grid-3 { grid-template-columns: 1fr; }
  .fl-door { padding: 1.1rem; }
  .block-container { padding-left: 1.1rem !important; padding-right: 1.1rem !important; }
}
</style>
"""


def inject_theme() -> None:
    """Inject the FinLens theme CSS into the current page. Idempotent."""
    st.markdown(_THEME_CSS, unsafe_allow_html=True)
