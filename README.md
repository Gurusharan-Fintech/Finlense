# FinLens AI

**Translates Wall Street into a walk down your street.**

FinLens AI is a financial literacy app built around two doors:

- **Companies** — search a US-listed company and read its price history, volume, and a short plain-English summary in the Professional Dashboard.
- **Concepts** — browse financial terms by category and difficulty, with plain explanations, worked examples, formulas, and common mistakes.

The longer plan adds short analogy videos and slide decks for both doors. Those are not built yet.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Streamlit](https://img.shields.io/badge/streamlit-app-success)
[![Streamlit App](https://img.shields.io/badge/Streamlit-Live%20Demo-brightgreen?logo=streamlit)](https://finlense12345676.streamlit.app/)

## What works now (Phase 0)

- **New design system** across all pages: off-white canvas, ink borders, hard offset shadows, lime and blue accents. Defined in `ui/theme.py` and `ui/components.py`.
- **Home with two doors**: live company search and live concept search, plus the term of the day and the current niche shelf.
- **Company search** over the S&P 500 (`data/sp500.csv`), with an optional toggle for all US-listed tickers (`data/us_tickers.csv`). Search matches symbol and name, and Yahoo ticker formatting is handled (`BRK.B` becomes `BRK-B`).
- **Financial concepts library** (`data/terms.json`, `pages/3_Concepts.py`): 9 categories, subcategories, Easy/Intermediate/Advanced difficulty, searchable terms with one-liners, explanations, examples, formulas, common mistakes, related terms, and 3 quiz questions per term. Quiz questions are stored as data; the interactive quiz mode is not built yet.
- **Professional Dashboard** (`pages/4_Professional_Dashboard.py`): 1-year OHLC chart with 200-day moving average, volume chart, rule-based or Ollama summary, and Excel and PDF export.
- **YouTube unlisted video metadata scaffold** (`data/videos.json`, `core/videos.py`, `ui/components.py`): stores YouTube video IDs, target, niche, title, script, and date, and embeds a video when an ID is present. The registry is empty in Phase 0, so video shelves show placeholders.

## Planned for later phases

None of the following is live yet:

- Short AI analogy videos in trending niches, with a video hub and niche picker (Phase 3).
- PPT generator for companies and concepts (Phases 1 and 2).
- Interactive quizzes: per term, per category, and mixed (Phase 2).
- Automated 14-day niche refresh job that proposes new niches for approval (Phase 3).
- Supabase accounts and saved progress (later).
- Indian stocks (later).

## Build plan

`BUILD_PLAN.md` in the repo root holds the full product direction, data schemas, and build rules. The phase order is:

1. **Phase 0 — Foundation:** design system, navigation, Home with two doors, data loaders, README.
2. **Phase 1 — Companies:** dashboard v2, S&P 500 and all-US search, company PPT.
3. **Phase 2 — Concepts:** full terms dataset, term pages, quizzes, concept PPT.
4. **Phase 3 — Analogies:** video pipeline, seed videos, video hub, niche refresh job.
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
  1_Analogies.py               Video hub placeholder (Phase 3)
  2_PPT_Generator.py           Deck generator placeholder (Phases 1-2)
  3_Concepts.py                Terms browse, search, term detail
  4_Professional_Dashboard.py  Company dashboard and exports
core/
  config.py                    Secrets loading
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
  videos.json                  YouTube unlisted video metadata
scripts/
  refresh_sp500.py             Rebuild S&P 500 list
  refresh_us_tickers.py        Rebuild US ticker list
log.md                         Change log
.streamlit/
  config.toml                  Streamlit theme and server settings
  secrets.toml.example         Example secrets file
```

## Content refresh

- **Stock lists (monthly):** run `python scripts/refresh_sp500.py` and `python scripts/refresh_us_tickers.py` to rebuild `data/sp500.csv` and `data/us_tickers.csv`.
- **Niches (every 14 days):** `data/niches.json` tracks `updated_at` and `cadence_days: 14`. The refresh job proposes 2-3 new niches from current trends; they go live after manual approval, then the featured shelf is regenerated.
- **Videos:** generated in batch and uploaded to YouTube as unlisted, then registered in `data/videos.json`. Streamlit Cloud does not render video on demand.

## Roadmap

- Dashboard v2 with plain-language metrics and so-what lines (Phase 1).
- Company and concept slide decks (Phases 1-2).
- Larger terms dataset and working quizzes (Phase 2).
- Analogy videos and the video hub (Phase 3).
- Supabase accounts, saved quiz progress, and niche approvals.
- Indian stocks, with a ticker mapping layer kept ready.

## Disclaimer

FinLens AI is for education only and is not investment advice. Do your own research before making financial decisions. Market data comes from `yfinance`, which is an unofficial data source and may be delayed, incomplete, or unavailable.
