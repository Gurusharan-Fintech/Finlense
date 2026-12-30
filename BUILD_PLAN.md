# FinLens AI — Build Plan v2

Date: 2026-12-30
Repo: https://github.com/Gurusharan-Fintech/Finlense
Live: https://finlense12345676.streamlit.app/

## 1. The new objective

FinLens AI is a Gen Z financial literacy app with two doors.

1. Companies. Understand any US-listed company in plain English.
2. Concepts. Understand any financial term or topic in plain English.

For both doors the app explains things in formats people already watch. A short AI-generated video in a trending niche, a clean slide deck, and a plain-English page. Concepts also get a quiz to practise.

Tagline stays: "Translates Wall Street into a walk down your street."

What changed from v1:
- Storytelling and Analogies merge into one video-first page called Analogies. They are the same idea.
- Concepts become a full track next to companies: terms library, term pages, quizzes, videos, PPTs.
- Professional Dashboard stays companies-only and is rebuilt around understanding, not raw numbers.
- Stock universe goes from 17 hardcoded tickers to the S&P 500 and then all US stocks.
- PPT Generator covers companies and concepts.
- The whole UI is rebuilt. No emoji headers, no purple gradients, no oversized buttons.

## 2. What we need to incorporate

| Area | Feature | What it does |
| --- | --- | --- |
| Global | Design system | One visual language across every page |
| Global | Home with two doors | Search a company or a concept |
| Global | Navigation and search | Move between tracks without losing context |
| Companies | Stock search | S&P 500, then all US stocks |
| Companies | Dashboard v2 | Plain-English company analysis |
| Companies | Analogy video | 30-45s video in a trending niche |
| Companies | PPT | Investor-style deck |
| Concepts | Terms library | Categories, subcategories, difficulty, search |
| Concepts | Term page | Plain meaning, example, formula, common mistake |
| Concepts | Quiz | Practice per term, per category, mixed |
| Concepts | Analogy video | 30-45s video in a trending niche |
| Concepts | PPT | Teaching deck |
| Analogies | Video hub | Pick target and niche, watch |
| Analogies | Niche refresh | New niches every 14 days from TikTok and Instagram trends |
| Ops | log.md | Change log after every prompt |
| Ops | README v2 | New story, setup, architecture |
| Ops | Secrets | LLM, TTS, stock footage keys |

## 3. Page by page

### 3.1 Home

Objective: route a visitor to a company or a concept in five seconds, and show what is new.

Contents:
- Hero: headline, tagline, two search boxes. "Search a company" and "Search a concept".
- This fortnight shelf: the current niche and 2-3 newest videos.
- Term of the day.
- Three-step "How FinLens works" strip.

How to build:
- `app.py` becomes the Home page. `st.navigation` handles routing.
- Search uses cached ticker and term indexes. Filters on symbol, name, term.
- Custom HTML/CSS components for hero and cards, styled from `ui/theme.py`.

### 3.2 Analogies (video hub)

Objective: explain any company or concept through a short AI video in a trending niche.

Contents:
- Target picker: Company or Concept.
- Niche picker: current niches from `data/niches.json` (Roblox brainrot, car edits, perfume ads, niche meme formats, and so on). Niches are proposed by the 14-day job and go live after your approval.
- Video player in a vertical 9:16 frame.
- "How the analogy maps" breakdown under the video. Each part of the analogy and what it stands for.
- Refresh badge: "Niches updated X days ago, next refresh in Y days".
- New-this-fortnight shelf.

How to build:
- Videos are pre-generated MP4s uploaded to YouTube as unlisted and embedded in the app. See section 5.
- Video key: `{target_type}:{target_id}:{niche_id}:{version}`.
- Metadata in `data/videos.json` holds the YouTube video id, title, niche, target, script and created date. The page reads it and does no live rendering.
- `pages/1_Analogies.py` replaces `1_Storytelling.py` and `3_Analogies.py`.

### 3.3 Concepts

Objective: make every complex financial term understandable and testable.

Contents:
- Category grid: Investment Banking, Quant, Accounting, Corporate Finance, Markets and Trading, Economics, Personal Finance, Fintech.
- Subcategory filters inside each. Example, IB: M&A, ECM, DCM, valuation.
- Difficulty filter: Easy, Intermediate, Advanced.
- Search across term and one-liner.
- Term page: one-liner, plain explanation, real example with numbers, formula if any, common mistake, related terms, buttons for Watch analogy, Get PPT, Take quiz.
- Quiz mode: per term (3 questions), per category (5 random terms), mixed (10 questions). Instant feedback with explanation, score, retry.

How to build:
- `data/terms.json` schema: id, term, category, subcategory, difficulty, one_liner, explanation, example, formula, common_mistake, related, quiz, sources.
- `core/terms.py` loads and filters.
- `pages/3_Concepts.py` handles browse and term page. Quiz state in `st.session_state`.
- Launch target: 200-300 terms across 6-8 categories. Expand after launch.

### 3.4 Professional Dashboard

Objective: understand a company in 60 seconds without opening a 10-K.

Contents:
- Header: company name, ticker, sector, price, daily change, market cap.
- "What this company does" in two plain lines.
- Price chart with 1M / 6M / 1Y / 5Y tabs. Clean area chart by default, candlestick optional.
- "At a glance" cards. Every number has a plain label and a so-what line:
  - P/E: "You pay $28 for every $1 of yearly profit."
  - Revenue growth: "Sales grew 8% last year."
  - Profit margin: "Keeps 25 cents of every $1 of sales."
  - Debt: "Owes 1.2x its yearly profit."
  - Dividend: "Pays 0.5% a year."
  - 52-week position: "Sits 12% below its 1-year high."
- Valuation card: cheap or expensive against its own history and sector.
- "Three things to know": short summary. LLM if a key is available, rule-based fallback.
- Buttons: Watch the analogy video, Download the deck.

How to build:
- `core/market.py`: yfinance fetch with `st.cache_data(ttl=900)`. Handles missing fields.
- Metrics dictionary maps raw fields to plain labels and explanations.
- Plotly charts styled from theme tokens.
- `pages/4_Professional_Dashboard.py` rewritten.
- US convention: green up, red down.

### 3.5 PPT Generator

Objective: give a downloadable deck for a company or a concept.

Contents:
- Mode toggle: Company or Concept.
- Pick target.
- Deck outline preview before download.
- Download .pptx.

Company deck (8 slides): Title, What it does, Snapshot, Price performance, Financials, Valuation, Risks, Takeaway.
Concept deck (6 slides): Title, Definition, How it works, Worked example, Formula and pitfalls, Quick check.

How to build:
- `core/ppt.py` with python-pptx. One theme file for colours, fonts, layout.
- Charts rendered as PNG and placed on slides.
- AI writes slide bullets from the same facts the dashboard uses.
- `pages/2_PPT_Generator.py` rewritten.

## 4. Data and content

### 4.1 Stock universe

- `data/sp500.csv`: symbol, name, sector, sub-industry, HQ, date added. Built by `scripts/refresh_sp500.py` from Wikipedia. Refresh monthly.
- `data/us_tickers.csv`: all US-listed symbols from NASDAQ Trader lists (nasdaqlisted.txt, otherlisted.txt). ETFs and test issues filtered out. Refresh monthly.
- Ticker mapping: BRK.B becomes BRK-B for Yahoo.
- Search: S&P 500 default, "All US stocks" toggle. Text filter on symbol and name.
- Indian stocks: later. Keep the mapping layer ready.

### 4.2 Market data

- yfinance for quotes, history, info, financials. Free and unofficial.
- Cache 15 minutes for quotes, 24 hours for company profile and financials.
- Friendly error states for missing or delisted tickers.
- If yfinance becomes unreliable, swap in a paid API (FMP, Finnhub, Polygon) behind the same `core/market.py` interface.

### 4.3 Terms dataset

- Categories: Investment Banking, Quant, Accounting, Corporate Finance, Markets and Trading, Economics, Personal Finance, Fintech.
- Subcategories inside each. Difficulty: Easy, Intermediate, Advanced.
- 200-300 terms at launch, 3-5 quiz questions each.
- Sources noted per term where useful (Investopedia, CFI, textbooks).
- Plain English first, jargon second.

### 4.4 Niches dataset

- `data/niches.json`: id, name, description, why it is trending, visual style, hook patterns, caption rules, music cue, added_at, active.
- Refresh every 14 days. See section 5.3.

## 5. The analogy video engine

### 5.1 Pipeline

1. Script. LLM writes a 30-45s script in JSON: hook (first 2 seconds), 4-6 beats, punchline, CTA. Each beat has caption text (max 12 words), visual cue, on-screen text. Prompt takes target facts, niche, and format rules.
2. Voice. TTS per beat. Start with Edge-TTS (free), upgrade to ElevenLabs if needed. Measure beat durations.
3. Visuals. Per-niche template: stock clips (Pexels/Pixabay), AI images with slow zoom, meme template with caption. Vertical 1080x1920.
4. Assembly. FFmpeg or MoviePy. Burn captions, sync beats to audio, add music bed. Output MP4 H.264, target under 10MB.
5. Publish. Upload the MP4 to YouTube as unlisted, save the YouTube video id and metadata to `data/videos.json`. The page embeds it.

### 5.2 Runtime constraint

Streamlit Cloud cannot render video on demand reliably (CPU, timeouts, ffmpeg). Generate in batch with `scripts/generate_videos.py` on the local machine or CI, upload to YouTube as unlisted, then update `data/videos.json`. On-demand generation comes later behind a job queue.

### 5.3 Niche refresh every 14 days

- `data/niches.json` stores `updated_at` and `cadence_days: 14`.
- A scheduled job every 14 days researches what is trending on TikTok and Instagram (trend reports, web search, manual list as fallback).
- It proposes 2-3 new niches with hook patterns and visual templates. You approve.
- After approval, batch-regenerate the featured shelf and update `updated_at`.
- The Analogies page shows the current niche set and a countdown to the next refresh.

### 5.4 Cost and control

- Template motion graphics + TTS + stock/AI images: low cost per video, predictable, easy to keep on-brand.
- Full AI video generation (Veo, Kling, Runway): better looking, higher cost, slower. Optional upgrade for hero videos.
- Recommendation: start template-based, then add AI video for top videos.

## 6. Design direction (locked 2026-12-30)

Apple-like clarity with a playful neo-brutalist layer.

- Apple base: calm layout, big confident type, generous whitespace, strong hierarchy, smooth transitions, one idea per screen, real content (video posters, charts) instead of decoration.
- Neo-brutalist layer: thick ink borders (2-3px), hard offset shadows with no blur, chunky rounded cards, sticker-like chips and labels, bold accent blocks, visible grid.
- Palette: off-white canvas, ink black, one or two bright accents (lime and electric blue). No purple gradients.
- Type: large tight display headings, clean sans body, mono for numbers and tickers.
- No emoji headers, no 500px buttons, no centered walls of text.
- Every number gets a plain label and a so-what line.
- Mobile-first for video pages, desktop-first for dashboard.
- `ui/theme.py` holds colour, type, spacing, border and shadow tokens. `ui/components.py` holds hero, stat card, video card, term card, quiz card.

## 7. Proposed repo structure

```
app.py                  Home
pages/
  1_Analogies.py
  2_PPT_Generator.py
  3_Concepts.py
  4_Professional_Dashboard.py
core/
  market.py             yfinance fetch and cache
  stocks.py             ticker search
  terms.py              terms load, filter, quiz
  niches.py             niches load
  videos.py             video registry
  ai.py                 LLM wrapper (Gemini, OpenAI, Groq)
  scripts.py            analogy script prompts
  ppt.py                deck builder
  summary.py            plain-English company summary
ui/
  theme.py
  components.py
data/
  sp500.csv
  us_tickers.csv
  terms.json
  niches.json
  videos.json
static/
  videos/
scripts/
  refresh_sp500.py
  refresh_us_tickers.py
  generate_videos.py
  refresh_niches.py
log.md
README.md
requirements.txt
.streamlit/
  config.toml
  secrets.toml.example
```

## 8. Build phases

Phase 0 — Foundation
- New design system and navigation. Home with two doors.
- Data loaders: S&P 500 and all US tickers, terms schema, niches schema.
- log.md and README v2 skeleton.
- Done when: the app looks new, search works, the old dashboard is still reachable.

Phase 1 — Companies
- Dashboard v2 with plain labels and so-what lines.
- S&P 500 and all US search.
- Company PPT.
- Done when: pick any US stock, understand it, download a deck.

Phase 2 — Concepts
- Terms dataset v1 (200-300 terms).
- Concepts browse, term page, quiz.
- Concept PPT.
- Done when: browse, learn, and test any term.

Phase 3 — Analogies
- Script, TTS, visual templates, render pipeline.
- 10-20 seed videos across 3-4 niches.
- Analogies page with niche picker and refresh badge.
- Niche refresh job every 14 days.
- Done when: watch a company or concept explained through a trending niche.

Phase 4 — Polish
- Home shelves, trending, mobile layout, loading and error states, README screenshots.
- Done when: the demo is shippable.

Every phase ends with: AppTest all pages, commit, push to main, append to log.md.

## 9. Working rules from now on

- Every code change: commit, push to main, update log.md in the same push.
- log.md entry format: date, prompt in one line, what changed, files touched, why, how to see it.
- Test all pages before pushing. Never leave main broken.
- README updated when a feature lands.
- Memory updated when the direction changes.

## 10. README v2 outline

- Title, tagline, one-paragraph pitch with two doors.
- What you can do: Companies (dashboard, video, deck), Concepts (library, quiz, video, deck), Analogies (video hub, fortnightly niches).
- Screenshots and GIFs.
- How it works: architecture and repo map.
- Run locally: pip install, streamlit run, secrets.
- Content refresh: stock lists monthly, niches every 14 days, videos in batch.
- Roadmap: Indian stocks, on-demand video, accounts and streaks.
- Disclaimer: educational only, not investment advice. yfinance is unofficial.

## 11. Decisions (locked 2026-12-30)

1. Stack: Streamlit with a fully custom UI. Supabase is optional and gets added only where convenient (quiz progress, accounts, niche approvals), through supabase-py and Streamlit secrets.
2. LLM: Gemini is locked for video scripts and animation copy. Financial summaries and PPT copy start on Gemini too. Keep a provider-agnostic wrapper in `core/ai.py` so Grok can be swapped in per task if testing shows it is better. Research note: as of 29 Dec 2026, Gemini 4 Neon sits around 59.4 on Artificial Analysis v5.1.1, ahead of the leaked Grok 4.8 score of 56.8, and Gemini has a free API tier through Google AI Studio. Grok is stronger on real-time info and punchy hooks. Decision: Gemini default, Grok optional for summaries and PPTs after an A/B test.
3. Video style: template motion graphics with TTS and AI images first. Full AI video generation later.
4. Video storage: YouTube unlisted embeds. `data/videos.json` stores the YouTube video id and metadata.
5. Niche refresh: the 14-day job proposes 2-3 new niches with templates and waits for your approval. You can add more before the batch runs.
6. Terms: 200-300 terms at launch. High-finance job categories get the deepest coverage: Investment Banking, Private Equity, Quant. Then Accounting, Corporate Finance, Markets and Trading, Economics, Personal Finance, Fintech.
7. Design: Apple-like clarity plus playful neo-brutalist styling. See section 6.
8. Stock data: yfinance only for now.
9. Working copy: repo cloned at `C:/Users/gurus/Documents/Finlens`, main tracks origin/main. BUILD_PLAN.md lives there too.
10. Tagline stays: "Translates Wall Street into a walk down your street."

Still open:
- Quiz progress: session-only first, or Supabase accounts and saved progress from day one?
- Supabase: do you already have a project and keys, or should we create it when we need it?
