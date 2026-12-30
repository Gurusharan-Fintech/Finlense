# FinLens AI

**Translates Wall Street into a walk down your street.**

FinLens AI is a financial literacy app built around two doors:

- **Companies** — search a US-listed company and read its price history, volume, and a short plain-English summary in the Professional Dashboard.
- **Concepts** — browse financial terms by category and difficulty, with plain explanations, worked examples, formulas, and common mistakes.

Each door also has short analogy videos in trending niches, so you can watch a company or a financial concept explained through a meme, car edit, perfume ad, or other format.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Streamlit](https://img.shields.io/badge/streamlit-app-success)
[![Streamlit App](https://img.shields.io/badge/Streamlit-Live%20Demo-brightgreen?logo=streamlit)](https://finlense12345676.streamlit.app/)

## What works now (Phases 0-3)

- **New design system** across all pages: off-white canvas, ink borders, hard offset shadows, lime and blue accents. Defined in `ui/theme.py` and `ui/components.py`.
- **Home with two doors**: live company search and live concept search, plus the term of the day and the current niche shelf.
- **Company search** over the S&P 500 (`data/sp500.csv`), with an optional toggle for all US-listed tickers (`data/us_tickers.csv`). Search matches symbol and name, and Yahoo ticker formatting is handled (`BRK.B` becomes `BRK-B`).
- **Financial concepts library** (`data/terms.json`, `pages/3_Concepts.py`): 210 terms across 9 categories and subcategories, with Easy/Intermediate/Advanced difficulty, search, one-liners, plain explanations, worked examples, formulas, common mistakes, related terms, and 630 quiz questions. High-finance categories have the deepest coverage: Investment Banking 30, Private Equity 30, Quant 30.
- **Interactive quizzes** (`core/quiz.py`, `pages/3_Concepts.py`): per term, per category, and mixed modes. Instant feedback with explanations, score summary, and retry. Term detail pages also have a one-click quiz for that term.
- **Concept PPT Generator** (`pages/2_PPT_Generator.py`, `core/ppt.py`): 6-slide .pptx deck for any term (Title, Definition, How it works, Worked example, Formula and pitfalls, Quick check) with a quiz question on the last slide.
- **Professional Dashboard v2** (`pages/4_Professional_Dashboard.py`): company header with price, daily change and market cap, two plain lines on what the company does, period selector (1M/6M/1Y/5Y) with area or candlestick chart, eight at-a-glance cards with plain labels and so-what lines, three things to know, valuation note, and Excel and PDF export. Gemini summaries are used when available, with a rule-based fallback.
- **Company PPT Generator** (`pages/2_PPT_Generator.py`, `core/ppt.py`): builds an 8-slide .pptx deck for any selected company (Title, What it does, Snapshot, Price performance, Financials, Valuation, Risks, Takeaway) using the same Yahoo Finance facts as the dashboard. Works with or without an AI key.
- **Analogies video hub** (`pages/1_Analogies.py`): pick a company or concept and a trending niche, watch the matching 30-45 second vertical video, and read a beat-by-beat breakdown of how the analogy maps back to the finance. Includes 12 playable seed videos and a niche-filtered shelf.
- **Video pipeline** (`core/video_script.py`, `core/video_render.py`, `scripts/generate_videos.py`): builds fact-grounded short-form scripts from Yahoo Finance or the terms library, generates neural voiceover with edge-tts, and renders 9:16 motion-graphics MP4s with Pillow and ffmpeg. Gemini is used for script copy when available, with a deterministic fallback.
- **Niche refresh workflow** (`scripts/refresh_niches.py`, `data/niche_proposals.json`): on a 14-day cycle, proposes 2-3 new short-video niches for approval. Nothing goes live until `--approve` is run. YouTube unlisted video IDs can be added to `data/videos.json` later; local MP4s play immediately.

## Planned for later phases

None of the following is live yet:

- Supabase accounts and saved progress (later).
- Indian stocks (later).

## Build plan

`BUILD_PLAN.md` in the repo root holds the full product direction, data schemas, and build rules. The phase order is:

1. **Phase 0 — Foundation (done):** design system, navigation, Home with two doors, data loaders, README.
2. **Phase 1 — Companies (done):** dashboard v2, S&P 500 and all-US search, company PPT.
3. **Phase 2 — Concepts (done):** 210-term dataset, term pages, interactive quizzes, concept PPT.
4. **Phase 3 — Analogies (done):** video pipeline, 12 seed videos, video hub, niche refresh approval workflow.
5. **Phase 4 — Polish:** home shelves, mobile layout, loading and error states, screenshots.

## Run locally

```bash
git clone https://github.com/Gurusharan-Fintech/Finlense.git
cd Finlense
pip install -r requirements.txt
cp .env.example .env
streamlit run app.py
```

On Windows, copy `.env.example` to `.env` instead of using `cp`:

```powershell
copy .env.example .env
```

Set optional keys in `.env` for local runs. On Streamlit Cloud, put the same keys in **Settings -> Secrets** (`.streamlit/secrets.toml`). Both `.env` and `.streamlit/secrets.toml` are gitignored, so secrets stay out of the repo. Only `.env.example` and `.streamlit/secrets.toml.example` are tracked.

## Repo map

```
app.py                         Home, navigation, two-door search
pages/
  1_Analogies.py               Video hub, niche picker, beat breakdown
  2_PPT_Generator.py           Company PPT generator
  3_Concepts.py                Terms browse, search, term detail
  4_Professional_Dashboard.py  Company dashboard v2 and exports
core/
  config.py                    Secrets loading
  market.py                    Cached yfinance prices, company info, financials
  metrics.py                   Plain-language metric labels and so-what lines
  ai.py                        Gemini wrapper with cached summaries and deck copy
  quiz.py                      Quiz sampling, scoring and summary
  video_script.py              Fact-grounded short-video script builder
  video_render.py              TTS and 9:16 motion-graphics MP4 renderer
  ppt.py                       8-slide company deck builder
  concept_ppt.py               6-slide concept deck builder
  stocks.py                    S&P 500 and all-US ticker search
  terms.py                     Terms load, filter, term of the day
  niches.py                    Niches load and refresh countdown
  videos.py                    Video metadata registry
ui/
  theme.py                     Colours, type, CSS injection
  components.py                Hero, cards, chips, footer
data/
  sp500.csv                    S&P 500 constituents
  us_tickers.csv               All US-listed tickers
  terms.json                   Seed terms and quiz question data
  niches.json                  Active niches and refresh cadence
  niche_proposals.json         Pending niche proposals awaiting approval
  videos.json                  Video registry (local MP4 and YouTube IDs)
static/
  videos/                      Pre-rendered 9:16 analogy MP4s
scripts/
  refresh_sp500.py             Rebuild S&P 500 list
  refresh_us_tickers.py        Rebuild US ticker list
  generate_videos.py           Batch render analogy videos
  refresh_niches.py            Propose or approve niches every 14 days
log.md                         Change log
.streamlit/
  config.toml                  Streamlit theme and server settings
  secrets.toml.example         Example secrets file
```

## Content refresh

- **Stock lists (monthly):** run `python scripts/refresh_sp500.py` and `python scripts/refresh_us_tickers.py` to rebuild `data/sp500.csv` and `data/us_tickers.csv`.
- **Niches (every 14 days):** run `python scripts/refresh_niches.py` to write 2-3 proposals to `data/niche_proposals.json`. Nothing goes live until you run `python scripts/refresh_niches.py --approve`, which updates `data/niches.json` and its `updated_at` date.
- **Videos:** run `python scripts/generate_videos.py` to render MP4s into `static/videos/` and register them in `data/videos.json`. Upload to YouTube as unlisted and add the `youtube_id` when you want embeds instead of local playback. Streamlit Cloud does not render video on demand.

## Roadmap

- Completed: 210-term library, interactive quizzes, company and concept decks, 12 analogy videos and the video hub (Phases 0-3).
- Supabase accounts, saved quiz progress, and niche approvals.
- Indian stocks, with a ticker mapping layer kept ready.

## Disclaimer

FinLens AI is for education only and is not investment advice. Do your own research before making financial decisions. Market data comes from `yfinance`, which is an unofficial data source and may be delayed, incomplete, or unavailable.
