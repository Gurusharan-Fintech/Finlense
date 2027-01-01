# FinLens AI

**Translates Wall Street into a walk down your street.**

FinLens AI is a financial literacy website built around two doors:

- **Companies:** every S&P 500 company, with a swipeable clip, a plain-English page, a dashboard and a PowerPoint.
- **Concepts:** 210 finance terms sorted by job and by kind of word, with examples, formulas, common mistakes, quizzes and a PowerPoint.

![Python](https://img.shields.io/badge/python-3.11-blue)
[![FinLens Website](https://img.shields.io/badge/Website-Open%20FinLens-2b4eff)](https://gurusharan-fintech.github.io/Finlense/)

## Build plan

`BUILD_PLAN.md` holds the product direction. Version 3 (1 January 2027) reorganises the app around two doorways, Companies and Concepts, each with Scroll, Read and Deck. It also lists known bugs in the current version.

The public website built from that plan is in `site/`. See "Website" below.

The version 3 phases:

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
python scripts/build_site.py --no-decks
python -m http.server -d _site        # open http://localhost:8000
```

The website needs no keys. Only the video scripts can use a Gemini key: copy `.env.example` to `.env` and fill it in. `.env` is gitignored, so it stays out of the repo.

## Website

The site is plain HTML with no server. It covers the S&P 500 and all 210 concepts.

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

The website shows no Yahoo data. Only the video scripts still read it, through `core/market.py`, so check those figures before publishing a video.

`data/concept_groups.json` sorts the concepts by job and by use. Edit it to move a word; a test checks that no concept is left out.

`site/index.html` is the page shell, `style.css` the design, `app.js` the pages and navigation, and `story.js` the coins on the home page.

Clips are drawn in the browser by five reusable scenes in `site/clips.js`. They have no sound yet.

## Test

```bash
python -m unittest discover tests
```

## Repo map

```
core/
  config.py                    Secrets loading
  market.py                    Yahoo prices and company facts, for the video scripts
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
```

## Content refresh

- **Stock lists (monthly):** run `python scripts/refresh_sp500.py` and `python scripts/refresh_us_tickers.py` to rebuild `data/sp500.csv` and `data/us_tickers.csv`.
- **Niches (every 14 days):** run `python scripts/refresh_niches.py` to write 2-3 proposals to `data/niche_proposals.json`. Nothing goes live until you run `python scripts/refresh_niches.py --approve`, which updates `data/niches.json` and its `updated_at` date.
- **Videos:** run `python scripts/generate_videos.py` to render MP4s into `static/videos/` and register them in `data/videos.json`. Upload to YouTube as unlisted and add the `youtube_id` when you want embeds instead of local playback.

## Disclaimer

FinLens AI is for education only and is not investment advice. Do your own research before making financial decisions. Company figures come from SEC filings and may be out of date or incomplete. Each page shows its dates.
