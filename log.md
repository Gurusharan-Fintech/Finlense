# Change log

Newest first. Every change gets one entry: date and time, prompt, what changed, files, why, how to see it.

## 2027-01-01 CST (+0800) — Streamlit removed
- Prompt: no more Streamlit, delete the old pages and push.
- Deleted `app.py`, `pages/`, `ui/`, `.streamlit/` and `.devcontainer/`. This also removes the old PDF and Excel exports. Git history still has them.
- Kept the code in `core/` that the website and the video scripts use, and took Streamlit out of it. Results are now kept in memory for one run with Python's own `functools.cache`.
- Dropped streamlit, plotly, reportlab and openpyxl from `requirements.txt`, and the two tests that opened the old pages.
- Files: the folders above, `core/`, `requirements.txt`, `tests/test_phase0.py`, `README.md`, `BUILD_PLAN.md`, `log.md`.
- Why: the website on GitHub Pages is the only app, and the SEC update works from GitHub.
- How to see it: the website looks and works the same.

## 2027-01-01 CST (+0800) — Quicker home page, glass cards and concepts by job
- Prompt: faster scroll animation that finishes within three scrolls, a simpler opening with the doors earlier, glass cards that stay neo-brutalist, a card dashboard, and concepts sorted by profession and by use.
- Opening: says what FinLens does and shows both doors on the first screen. Each scroll step plays a full, timed move, so two clicks of a mouse wheel finish it. The company picker moved further down the page.
- One card style everywhere: frosted white, ink outline, hard shadow, and a lift when the pointer is over it. Companies, concepts, saved items and the dashboard all use it.
- Companies: cards in a grid, biggest sales first, with what each keeps from $1, a small sales chart and a Save button. Sector links above.
- Dashboard: cards for price, where $1 goes, the risk, key numbers with five-year bars, results and official sources.
- Concepts: 14 job areas, and a second sort by use: Must know, Everyday words, On the job, Deep cuts, Warning signs, Wild names and Has a formula. A concept can belong to several jobs.
- Filters: one panel with live counts. Concepts filter by job, kind of word, difficulty, clip and saved. Companies filter by sector, yearly sales, cents kept from $1, sales growth, recent report, clip and saved. Both can be reordered, and active filters show as removable buttons.
- Smoother: coins are redrawn only while they move, sample clips play only while pointed at, and sections off screen wait to be drawn.
- SEC test: a manual run on GitHub updated 503 of 503 companies with no failures, so the daily update can stay on GitHub.
- The website is now the only public app. Streamlit is no longer used for hosting. The old Streamlit files are still in the repo because they hold PDF and Excel exports the website does not have.
- Files: `data/concept_groups.json`, `scripts/build_site.py`, `site/app.js`, `site/story.js`, `site/style.css`, `tests/test_site.py`, `README.md`, `BUILD_PLAN.md`, `log.md`.
- Why: the old opening tied every movement to scroll distance and took about 28 wheel clicks, and it did not say what the app was.
- How to see it: open the home page and scroll twice, then open Companies and Concepts.

## 2027-01-01 CST (+0800) — Coins no longer cover the home page text
- Prompt: push to main (found while checking the live site).
- The coins now start below the text, and headings shrink in short windows.
- The bottom menu now fits on very small phones, where "Saved" was cut off.
- Files: `site/story.js`, `site/style.css`, `log.md`.
- Why: in small, short windows the coins were drawn on top of the opening text.
- How to see it: open the home page in a window about 640 by 670.

## 2027-01-01 CST (+0800) — New home page and navigation
- Prompt: a better hero with scroll animation and a high-end look, plus ten named navigation pieces.
- New opening: one dollar drawn as 100 coins. Scrolling sorts them with real figures for Walmart, Apple, any company the visitor picks, then the 50/30/20 rule. Below it: the two doors, a sideways row of clips, yearly results, slides and a quiz.
- Added: a top bar that grows into search and shrinks while scrolling, a menu that drops over the page, a push-down filter drawer, pull-to-refresh, badges, a round action button, segmented controls, breadcrumbs and combo boxes.
- Removed the hard shadows. Visitors who ask their device for less motion get still states.
- Files: `site/index.html`, `site/style.css`, `site/app.js`, `site/story.js`, `tests/test_site.py`, `log.md`, `README.md`.
- Why: the old opening was two flat blocks that did not show what FinLens does.
- How to see it: open the home page and scroll.

## 2027-01-01 CST (+0800) — Company dashboard and licence-safe data
- Prompt: find free, up-to-date company data and add a professional dashboard to Companies.
- Added a Dashboard tab to every company page: stock chart, key numbers, up to five years and five quarters of results, what it owns and owes, investor relations, website and official filings.
- Website figures now come from SEC filings, descriptions from Wikipedia, websites from Wikidata and the chart from TradingView. All Yahoo data is gone from the website, including P/E, market value and stored prices. Fiserv is now included, so all 503 listings are there.
- Company clips and PowerPoints use the same SEC figures. The daily update now reads the SEC.
- Known gaps: some companies do not report every figure in a standard form, and those show "Not reported". Exxon, Honeywell Aerospace and Vylor are newly registered and have no annual report there yet. The Streamlit app still uses Yahoo.
- Files: `scripts/refresh_fundamentals.py`, `scripts/refresh_profiles.py`, `scripts/build_site.py`, `scripts/refresh_sp500.py`, `core/ppt.py`, `core/stocks.py`, `data/fundamentals.json`, `data/profiles.json`, `data/sp500.csv`, `site/`, `tests/test_site.py`, `.github/workflows/site.yml`, docs. Removed `scripts/refresh_companies.py` and `data/companies.json`.
- Why: Yahoo's terms do not allow a public site to republish its data.
- How to see it: open any company on the website and choose Dashboard.

## 2027-01-01 CST (+0800) — Website button in the README
- Prompt: open the new website from the GitHub README, like the Streamlit button.
- Added an "Open FinLens" button and removed the two Streamlit badges, as asked. The Streamlit app itself is unchanged. The button works once GitHub Pages is switched on for the repository.
- Files: `README.md`, `log.md`.
- Why: one click from GitHub to the site.
- How to see it: open the repository page on GitHub and click the blue Website button.

## 2027-01-01 CST (+0800) — Public website
- Prompt: Normal website.
- Turned the prototype into a real site (`site/`) with 502 S&P 500 companies and all 210 concepts. Each has a Read page and a PowerPoint download. Companies with usable figures and 9 concepts also have a clip.
- Clips come from five reusable scenes filled with real numbers. They have no sound yet.
- Added scripts to fetch company facts and build the site, tests, and a GitHub Pages workflow.
- Fixed in shared code: descriptions cut short at initials such as "D.R. Horton", and deck text cut in the middle of a word.
- Known gaps: Fiserv (FISV) is missing because Yahoo returned no profile. Companies only have clips in the Cars and Pocket monsters niches.
- Files: `site/`, `scripts/refresh_companies.py`, `scripts/build_site.py`, `data/companies.json`, `tests/test_site.py`, `.github/workflows/site.yml`, `core/metrics.py`, `core/ppt.py`, `core/concept_ppt.py`, `.gitignore`, `BUILD_PLAN.md`, `README.md`, `log.md`.
- Why: a swipe feed needs a site that never sleeps and gives every page its own link.
- How to see it: run the three commands under "Website" in the README.

## 2027-01-01 CST (+0800) — Phase 0: five bug fixes and first tests
- Prompt: Fix the five bugs.
- Debt to equity in company decks now matches the dashboard (0.80x, not 79.5x), on both the Financials and Risks slides. The AI writer no longer receives the raw figure.
- Revenue growth is described as the latest quarter against the same quarter a year earlier, on the dashboard, in summaries, in new video scripts and in the text under existing company videos.
- Removed the niche approval section from the public Analogies page. Approvals still run through `scripts/refresh_niches.py`.
- Concept pages show a working "Watch analogy video" button when a video exists, and no button when it does not.
- `scripts/generate_videos.py` now adds to the video registry instead of replacing it, keeps YouTube ids, and stops if the registry file is damaged.
- Known gap: the AAPL, MSFT and AMZN videos still show the old growth wording in the picture and voice until they are rendered again.
- Files: `core/ppt.py`, `core/concept_ppt.py`, `core/metrics.py`, `core/video_script.py`, `data/videos.json`, `pages/1_Analogies.py`, `pages/2_PPT_Generator.py`, `pages/3_Concepts.py`, `scripts/generate_videos.py`, `tests/test_phase0.py`, `BUILD_PLAN.md`, `README.md`, `log.md`.
- Why: these errors were visible to students or could lose data.
- How to see it: Concepts -> Beta -> Watch analogy video. Run `python -m unittest discover tests`.

## 2027-01-01 CST (+0800) — Build Plan v3 and frontend prototype
- Prompt: Critique the build plan, find plot holes, design a better frontend, specify both doorways, and write a new plan. Follow the design-taste-frontend skill.
- Rewrote `BUILD_PLAN.md` as v3: two doorways with Scroll, Read and Deck in each, a critique of v2, 11 known bugs, reusable niche packs, rights and safety rules, and phases that end with student tests.
- Added a clickable design prototype with five sample clips drawn in code. It is not connected to the live app.
- Updated the build plan section in `README.md` and removed its outdated roadmap lists. No app code changed.
- Fixed seven review findings: the feed keeps your place, company clips show a risk and a date, paused clips show the finished picture, bad links and damaged saved data are handled, and the plan states exactly what was checked.
- Files: `BUILD_PLAN.md`, `design/prototype/index.html`, `design/prototype/font.css`, `design/prototype/OFL.txt`, `README.md`, `log.md`.
- Why: v2 had no scrolling feed, its videos were text cards, and the menu was organised by tool instead of by doorway.
- How to see it: open `design/prototype/index.html` in a browser.

## 2026-12-30 21:09 CST (+0800) — Phase 3 Analogies video hub, 12 seed videos, niche refresh
- Prompt: Start building phase 3 with agents, follow the design skill, log with proper date and timestamp.
- Added `core/video_script.py`: builds 30-45s short-video scripts grounded in real Yahoo Finance company facts or the terms library and shaped by the niche's hook patterns. Tries Gemini for copy, falls back to a deterministic rule-based generator when the API is unavailable.
- Added `core/video_render.py`: renders vertical 9:16 MP4s with Pillow motion graphics, neo-brutalist caption stickers, niche-specific visuals, edge-tts neural voiceover, and ffmpeg muxing. Beat durations come from measured audio.
- Added `scripts/generate_videos.py` and generated 12 seed MP4s into `static/videos/` (6 companies, 6 concepts across 4 niches: Roblox Brainrot, Car Edits, Perfume Ads, Niche Meme Formats). All 12 validated with ffprobe: 720x1280, 24fps, 28.44-37.20s, 0.45-1.36MB each, 9.39MB total, with audio.
- Rebuilt `pages/1_Analogies.py` as the video hub: niche picker with fortnight badge, company/concept target picker, inline MP4 playback or YouTube unlisted iframe, beat-by-beat "How the analogy maps" breakdown, niche-filtered video shelf, and pending niche proposals. Fixed a Streamlit widget-state bug on shelf clicks and corrected section numbering after visual review.
- Updated `app.py` trending shelf to play real featured videos on Home.
- Added `scripts/refresh_niches.py` and `data/niche_proposals.json`: 14-day niche refresh proposes 2-3 new niches for approval; nothing activates without `--approve`. Three initial proposals are pending.
- Added `edge-tts` and `pillow` to `requirements.txt` and updated README v2 for Phases 0-3.
- Files: `core/video_script.py`, `core/video_render.py`, `scripts/generate_videos.py`, `scripts/refresh_niches.py`, `data/videos.json`, `data/niche_proposals.json`, `static/videos/*.mp4`, `pages/1_Analogies.py`, `app.py`, `requirements.txt`, `README.md`, `log.md`.
- Why: make the combined Storytelling + Analogies door a real video experience with a controlled trend refresh cycle.
- How to see it: https://finlense12345676.streamlit.app/ -> Analogies, or Home -> This fortnight.

## 2026-12-30 19:56 CST (+0800) — Full Cloud rebuild to clear cached modules and 43-term data
- Prompt: Fix the live app serving stale 43-term data after Phase 2.
- Streamlit Cloud had synced new files without restarting the Python process, so old modules and `@st.cache_data` held the previous 43-term dataset.
- Added `matplotlib` to `requirements.txt`. It is used by the optional price chart in company decks and its addition forces Streamlit Cloud to rebuild the environment and restart the app cleanly.
- Files: `requirements.txt`, `log.md`.
- Why: clear cached Python modules and cached term data on the live app.
- How to see it: https://finlense12345676.streamlit.app/ -> Concepts should show All (210).

## 2026-12-30 19:53 CST (+0800) — Make Phase 2 pages independent of newly added symbols in old modules
- Prompt: Continue resolving the live Streamlit Cloud ImportError.
- The Cloud runtime kept cached versions of previously loaded modules (`core/terms.py`, `ui/components.py`) while reading new files fresh, so imports of newly added symbols failed.
- Added `core/concept_ppt.py` as a self-contained concept deck module and switched `pages/2_PPT_Generator.py` to import concept deck functions from it. Added a local `_render_quiz_card()` in `pages/3_Concepts.py` instead of importing `render_quiz_card` from `ui.components`.
- Files: `core/concept_ppt.py`, `pages/2_PPT_Generator.py`, `pages/3_Concepts.py`, `log.md`.
- Why: remove cross-module dependencies on symbols added to already-loaded files.
- How to see it: https://finlense12345676.streamlit.app/ -> Concepts -> Quiz and PPT Generator -> Concept.

## 2026-12-30 19:50 CST (+0800) — Fix live Cloud ImportError in quiz engine
- Prompt: Resolve the ImportError on the live Streamlit Cloud app.
- `core/quiz.py` imported `quiz_bank` by name from `core.terms`. The live Cloud environment kept raising `ImportError: cannot import name 'quiz_bank' from 'core.terms'` despite `origin/main` containing the function.
- Replaced the named import with a local `_quiz_bank()` helper built from the long-standing `core.terms.load_terms()` API. `core/terms.py:quiz_bank()` remains available for direct callers.
- Files: `core/quiz.py`, `log.md`.
- Why: remove the cross-module symbol dependency that broke the deployed app.
- How to see it: https://finlense12345676.streamlit.app/ -> Concepts -> Quiz.

## 2026-12-30 19:46 CST (+0800) — Trigger clean Streamlit Cloud rebuild after Phase 2
- Prompt: Fix the ImportError on the live Streamlit Cloud app.
- Live app showed `ImportError: cannot import name 'quiz_bank' from 'core.terms'` even though `origin/main` had both `core/quiz.py` and `core/terms.py` with `quiz_bank`. This was a stale Cloud container holding an older `core/terms.py`.
- Pushed a new commit to main to trigger a clean Streamlit Cloud rebuild.
- Files: `log.md`.
- Why: refresh the deployed Python modules on Streamlit Cloud.
- How to see it: https://finlense12345676.streamlit.app/ -> Concepts -> Quiz.

## 2026-12-30 19:38 CST (+0800) — Phase 2 Concepts library, quizzes and concept PPT
- Prompt: Start building phase 2 with agents, follow the design skill, log with proper date and timestamp.
- Expanded `data/terms.json` from 43 to 210 terms with 630 quiz questions across 9 categories. High-finance coverage is deepest: Investment Banking 30, Private Equity 30, Quant 30, then Accounting 25, Corporate Finance 25, Markets & Trading 25, Economics 15, Personal Finance 15, Fintech 15. Every term has a plain one-liner, explanation, worked example, formula where applicable, common mistake, related terms, sources, and 3 multiple-choice questions with explanations.
- Added `core/quiz.py` with per-term, per-category and mixed quiz sampling, scoring, and a plain-language score summary. Added `quiz_bank()` to `core/terms.py` and `render_quiz_card()` to `ui/components.py`.
- Updated `pages/3_Concepts.py` with a Library/Quiz switch and full quiz flow: mode and scope selection, one question at a time, instant feedback with explanation, next, final score, retry. Term detail now has one-click "Take quiz for this term" and "Get PPT" actions.
- Extended `core/ppt.py` with a 6-slide concept deck (Title, Definition, How it works, Worked example, Formula and pitfalls, Quick check) in the FinLens theme. Activated Concept mode in `pages/2_PPT_Generator.py` with term picker, outline preview, cached generation, and .pptx download.
- Updated README v2 for Phases 0-2.
- Files: `data/terms.json`, `data/terms_ib_pe_quant.json`, `data/terms_core.json`, `data/terms_other.json`, `core/quiz.py`, `core/terms.py`, `core/ppt.py`, `ui/components.py`, `pages/3_Concepts.py`, `pages/2_PPT_Generator.py`, `README.md`, `log.md`.
- Why: make the Concepts door a real learning tool with practice and downloadable slides.
- How to see it: https://finlense12345676.streamlit.app/ -> Concepts -> switch to Quiz or open a term, then Get PPT.

## 2026-12-30 18:28 CST (+0800) — Phase 1 Dashboard v2 and Company PPT Generator
- Prompt: The app is back up, start the next phase.
- Added `core/market.py` with cached yfinance price history, company info, financials, and a combined company snapshot. Handles MultiIndex columns, missing fields, and invalid tickers without crashing.
- Added `core/metrics.py` with eight at-a-glance cards (plain label, value, so-what hint), a plain rule-based company summary, valuation note, and three things to know.
- Added `core/ai.py` as a provider-agnostic Gemini wrapper with cached company summaries and deck copy. Gemini returned a regional block from this machine, so the app falls back cleanly to rule-based text and captions that state this.
- Rebuilt `pages/4_Professional_Dashboard.py` as Dashboard v2: header price/change/market cap cards, two-line company description, 1M/6M/1Y/5Y period selector with area or candlestick chart, eight so-what metric cards, three things to know, valuation note, Download company PPT handoff, and working Excel and PDF exports.
- Built `core/ppt.py` and `pages/2_PPT_Generator.py`: 8-slide company deck (Title, What it does, Snapshot, Price performance, Financials, Valuation, Risks, Takeaway) in the FinLens visual theme, with deck outline preview, generation cache, and .pptx download. Concept decks are marked as Phase 2.
- Added `python-pptx` and `requests` to `requirements.txt`. Updated README v2 to reflect Phase 1.
- Files: `core/market.py`, `core/metrics.py`, `core/ai.py`, `core/ppt.py`, `pages/4_Professional_Dashboard.py`, `pages/2_PPT_Generator.py`, `requirements.txt`, `README.md`, `log.md`.
- Why: turn the company door into a plain-English analysis tool with a downloadable deck.
- How to see it: https://finlense12345676.streamlit.app/ -> pick a company on Home -> Professional Dashboard -> Download company PPT.

## 2026-12-30 17:11 CST (+0800) — Trigger clean Streamlit Cloud redeploy
- Prompt: Fix the issue with Streamlit and reboot it.
- Live app was stuck on Streamlit Cloud's "taking longer than normal" BOOTING screen with the health endpoint timing out after the Phase 0 push. Code and requirements on origin/main were verified correct, so this was a Cloud build/container issue.
- Pushed a new commit to main to cancel the stalled build and trigger a fresh Streamlit Cloud deploy.
- Files: `log.md`.
- Why: Streamlit Community Cloud redeploys on every push to the connected branch.
- How to see it: https://finlense12345676.streamlit.app/

## 2026-12-30 16:42 CST (+0800) — Phase 0 foundation build
- Prompt: Start the build for Phase 0, use agents under one coherent contract, use the design-taste-frontend skill, and log with proper date and timestamp.
- New design system: Apple-like clarity plus playful neo-brutalist styling (off-white canvas, ink borders, hard offset shadows with no blur, lime and electric blue accents, chunky cards and sticker chips). Hidden default Streamlit chrome and added a compact in-app navigation bar.
- Home rebuilt with two working doors: company search over 503 real S&P 500 constituents plus an optional 7,370-symbol all-US index, and concept search over 43 seed terms in 9 categories with Easy/Intermediate/Advanced difficulty. Popular companies and concepts show on first load. Clicking a company opens the Professional Dashboard with the ticker carried over; clicking a concept opens its detail page.
- Added "This fortnight" niche shelf with 8 niche templates and a 14-day refresh countdown, term of the day, and a YouTube unlisted video metadata scaffold with empty registry.
- Concepts page: category chips with counts, subcategory and difficulty filters, search, term detail (plain explanation, example, formula, common mistake, related terms, sources, quiz question count). Interactive quiz, video, and PPT buttons are clearly marked as coming in later phases.
- Analogies and PPT Generator pages replaced with themed placeholders that state their objectives and current selection.
- Professional Dashboard kept all working logic (1y yfinance data, OHLC + 200-day MA, volume, rule-based/Ollama summary, Excel and PDF export) and added themed stat cards with plain labels and so-what lines plus a themed empty state.
- Added data loaders in `core/`, seed data in `data/`, and refresh scripts in `scripts/`. Added `python-dotenv` to `requirements.txt` with a fallback parser in `core/config.py`. Added `.streamlit/config.toml` and `.taste-skill/` to `.gitignore`.
- Wrote README v2 and committed `BUILD_PLAN.md` so the referenced plan lives in the repo.
- Files: `app.py`, `ui/theme.py`, `ui/components.py`, `core/*`, `data/*`, `scripts/*`, `pages/*` (deleted `Styles.css`, `pages/1_Storytelling.py`, `pages/3_Analogies.py`), `.streamlit/config.toml`, `requirements.txt`, `.gitignore`, `README.md`, `BUILD_PLAN.md`, `log.md`.
- Why: replace the skeleton UI with a coherent foundation that both doors can build on.
- How to see it: https://finlense12345676.streamlit.app/ or `streamlit run app.py` locally. Home, Concepts, Analogies, PPT Generator, and Professional Dashboard are all reachable.

## 2026-12-30 — Credentials wired and verified (.env, Supabase, Gemini)
- Prompt: Added Supabase and Gemini keys in `.env`, connected Supabase plugin.
- Added `.env` and `.env.*` to `.gitignore` (with `!.env.example`), so real keys are never committed.
- Added `.env.example` with placeholder names.
- Added `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` to local `.env` for runtime use. `SUPABASE_API_KEY` is an account-level personal token (`sbp_...`) and stays admin-only.
- Verified Gemini key: `gemini-flash-latest` answered (served by `gemini-3.8-flash`).
- Verified Supabase project FinLens (`ctjwgytubdxyhptdvouf`, us-west-2, Postgres 17.12): auth healthy, REST accepts the publishable key, public schema is empty.
- Files: `.gitignore`, `.env.example`, `log.md`. `.env` stays local and untracked.

## 2026-12-30 — Gemini key setup (secrets template and gitignore)
- Prompt: Help retrieve the Gemini API key.
- Added `.streamlit/secrets.toml.example` with a `GEMINI_API_KEY` placeholder.
- Added `.gitignore` so `.streamlit/secrets.toml`, `__pycache__` and virtualenvs are never committed.
- Added this `log.md`.
- Why: the key must stay out of the public repo.
- How to see it: copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and paste your key.

## 2026-12-30 — App restored (requirements, session key, dashboard fixes)
- Prompt: Bring the FinLens app back up and document the repo.
- Fixed invalid `plotly.graph_objects` and `plotly.express` entries in `requirements.txt` (Streamlit Cloud build failed).
- Fixed session key mismatch: `app.py` stored `selected_stock`, pages read `selected_ticker`.
- Dashboard: flattened yfinance MultiIndex columns, 1y window for the 200-day MA, escaped PDF text, seeked export buffers, added a rule-based summary fallback, `width="stretch"` for charts.
- Unarchived the GitHub repo and pushed commit 5522b5e.
- How to see it: https://finlense12345676.streamlit.app/
