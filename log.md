# Change log

Newest first. Every change gets one entry: date, prompt, what changed, files, why, how to see it.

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
