# FinLens AI

**Translates Wall Street into a walk down your street.**

FinLens AI is a financial literacy app built around two doors:

- **Companies** — search a US-listed company and read its price history, volume, and a short plain-English summary in the Professional Dashboard.
- **Concepts** — browse financial terms by category and difficulty, with plain explanations, worked examples, formulas, and common mistakes.

Each door also has short analogy videos in trending niches, so you can watch a company or a financial concept explained through a meme, car edit, perfume ad, or other format.

![Python](https://img.shields.io/badge/python-3.11-blue)
[![FinLens Website](https://img.shields.io/badge/Website-Open%20FinLens-2b4eff)](https://gurusharan-fintech.github.io/Finlense/)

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

## Build plan

`BUILD_PLAN.md` holds the product direction. Version 3 (1 January 2027) reorganises the app around two doorways, Companies and Concepts, each with Scroll, Read and Deck. It also lists known bugs in the current version.

The public website built from that plan is in `site/`. See "Website" below.

Version 2 is built (foundation, companies, concepts, analogies). The version 3 phases have not started:

0. **Repair and decide:** fix the known bugs, choose the platform and AI provider.
1. **Prove the flagship:** 20 acted-out clips in a real feed, tested with 10 students.
2. **Open both doors:** new home, door pages, target pages and decks.
3. **Widen the feed:** more niches, a weekly meme routine, quizzes and sharing.
4. **Launch:** licensing, accessibility and speed checks.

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

This starts the old Streamlit pages on your own computer. The public app is the [website](https://gurusharan-fintech.github.io/Finlense/).

Set optional keys in `.env` for local runs, or in `.streamlit/secrets.toml`. Both `.env` and `.streamlit/secrets.toml` are gitignored, so secrets stay out of the repo. Only `.env.example` and `.streamlit/secrets.toml.example` are tracked.

## Website

The new public site is plain HTML with no server. It covers the S&P 500 and all 210 concepts.

```bash
python scripts/refresh_fundamentals.py   # company figures from SEC filings (about 10 minutes)
python scripts/refresh_profiles.py       # descriptions, websites and investor links (about 5 minutes, run now and then)
python scripts/build_site.py          # build _site/ with every PowerPoint (--no-decks is faster)
python -m http.server -d _site        # open http://localhost:8000
```

`.github/workflows/site.yml` tests, builds and publishes it to GitHub Pages on every push to `main`, and refreshes the figures after each US trading day. It needs one setting: repository Settings, Pages, Source: GitHub Actions.

Each company page has a **Dashboard** tab: stock chart, key numbers, yearly and quarterly results, what it owns and owes, and links to investor relations and official filings.

| Shown on the website | Source | Terms |
|---|---|---|
| Sales, profit, cash, debt | SEC filings | Free to reuse, credit the SEC |
| Stock chart, about 15 minutes behind | TradingView widget | Free with its branding. Ask TradingView before adding ads or payments |
| Descriptions | Wikipedia | CC BY-SA 4.0, credit and link required |
| Company websites | Wikidata | CC0 |

The website shows no Yahoo data. The old Streamlit pages still do, so they are for local use only.

`data/concept_groups.json` sorts the concepts by job and by use. Edit it to move a word; a test checks that no concept is left out.

`site/index.html` is the page shell, `style.css` the design, `app.js` the pages and navigation, and `story.js` the coins on the home page.

Clips are drawn in the browser by five reusable scenes in `site/clips.js`. They have no sound yet.

## Test

```bash
python -m unittest discover tests
```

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
  fundamentals.json            Company figures from SEC filings, for the website
  profiles.json                Descriptions, websites and investor links, for the website
  niches.json                  Active niches and refresh cadence
  niche_proposals.json         Pending niche proposals awaiting approval
  videos.json                  Video registry (local MP4 and YouTube IDs)
static/
  videos/                      Pre-rendered 9:16 analogy MP4s
scripts/
  refresh_sp500.py             Rebuild S&P 500 list
  refresh_us_tickers.py        Rebuild US ticker list
  refresh_fundamentals.py      Fetch company figures from the SEC
  refresh_profiles.py          Fetch descriptions, websites and investor links
  build_site.py                Build the website into _site/
  generate_videos.py           Batch render analogy videos
  refresh_niches.py            Propose or approve niches every 14 days
tests/
  test_phase0.py               Checks for the Phase 0 fixes
  test_site.py                 Checks for the website build
site/                          Public website source
.github/workflows/site.yml     Publishes the website
log.md                         Change log
.streamlit/
  config.toml                  Streamlit theme and server settings
  secrets.toml.example         Example secrets file
```

## Content refresh

- **Stock lists (monthly):** run `python scripts/refresh_sp500.py` and `python scripts/refresh_us_tickers.py` to rebuild `data/sp500.csv` and `data/us_tickers.csv`.
- **Niches (every 14 days):** run `python scripts/refresh_niches.py` to write 2-3 proposals to `data/niche_proposals.json`. Nothing goes live until you run `python scripts/refresh_niches.py --approve`, which updates `data/niches.json` and its `updated_at` date.
- **Videos:** run `python scripts/generate_videos.py` to render MP4s into `static/videos/` and register them in `data/videos.json`. Upload to YouTube as unlisted and add the `youtube_id` when you want embeds instead of local playback. Streamlit Cloud does not render video on demand.

## Disclaimer

FinLens AI is for education only and is not investment advice. Do your own research before making financial decisions. Market data comes from `yfinance`, which is an unofficial data source and may be delayed, incomplete, or unavailable.
