# Nammakam: notes for coding agents

Telugu, voice-first co-founder for micro-entrepreneurs (GHCI 27 Hackathon, Problem Statement 1).
Read `README.md` for the product and architecture.

## Commands

Backend (run from `backend/`, Windows Git Bash paths shown):

- Install: `python -m venv .venv && ./.venv/Scripts/python -m pip install -r requirements.txt`
- Run API: `./.venv/Scripts/python -m uvicorn app.main:app --port 8787 --reload --reload-dir app`
- Tests (offline, no API keys needed): `./.venv/Scripts/python -m pytest -q`
- Live extraction accuracy (uses Gemini quota, about 3 minutes): `./.venv/Scripts/python -m tests.eval_extraction`
- Live walk-through against a running server: `./.venv/Scripts/python -m tests.live_chat tests/sample_te.mp3`

Frontend (run from `frontend/`):

- Install: `npm install`
- Dev server: `npm run dev` (http://localhost:5173, proxies `/api` to port 8787)
- Checks: `npm run typecheck`, `npm test`, `npm run build`
- Print check: `npm run check:print` (needs both servers running and Chrome). Run it after any change to
  layout or print styles: the jsdom tests cannot see CSS, and the Passport once printed as a blank page
  because the panel was hidden below the `lg` breakpoint, which is where paper width falls.

Before finishing a change run: backend `pytest`, frontend `typecheck` + `test` + `build`.

## Things to know

- The API port is **8787**, not 8000 (8000 is used by other software on the owner's machine).
- Keys live in `.env` at the repository root (`SARVAM_API_KEY`, `GEMINI_API_KEY`). Never commit or print them.
- The Gemini key is on a rate-limited tier. `app/ai/gemini.py` falls back along a model chain and waits
  briefly on HTTP 429. Keep live scripts slow (see `PAUSE` in `tests/`), and never call the real APIs from pytest:
  `tests/conftest.py` disables them.
- Principle to preserve: **the model extracts and phrases; code calculates.** Arithmetic belongs in
  `app/ledger.py`. Any model-written text containing numbers must go through `app/phrasing.py` (number guard).
- Scheme eligibility is rule code in `app/schemes.py` with official source URLs and a `VERIFIED_ON` date.
  Re-verify against the sources before changing a rule, and update the date.
- All fixed Telugu strings are in `app/te.py` so a native speaker can review them in one place.
- `app/demo.py` data and the Akka directory in `app/akka.py` are invented sample data and are labelled as such
  in the UI. Keep them labelled.
- New dependencies: choose versions published at least 7 days ago
  (`pip install --uploaded-prior-to <date>`, `npm install --before=<date>`).
