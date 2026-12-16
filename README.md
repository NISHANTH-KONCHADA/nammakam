# Nammakam (నమ్మకం, "trust")

**From spoken word to sanctioned loan.** A Telugu, voice-first co-founder for micro-entrepreneurs whose
business lives in their head instead of on paper. Built for the GHCI 27 Hackathon, Problem Statement 1
(Founder's Edge: GenAI for Equitable Entrepreneurship).

A tailor or tiffin seller sends voice notes the way she already does on WhatsApp. Her account book writes
itself, she gets advice from her own numbers, and within weeks she has bank-ready papers and has rehearsed
the bank meeting.

## What it does

| Step | What she does | What Nammakam does |
|---|---|---|
| **Cheppu** (speak) | Sends a voice note or a photo of a bill | Builds a ledger, reads each entry back, saves it once she confirms |
| **Telusuko** (understand) | Asks "how is my business?" or "should I buy a second machine?" | Answers from her own records: weekly picture, profit per product, a tested verdict |
| **Baaki** (dues) | Asks who owes her | Lists dues and drafts a polite Telugu reminder per customer, ready to send on WhatsApp |
| **Passport** | Asks for loan papers | Cash-flow statement, project report, Udyam draft and matched schemes with official sources |
| **Rehearsal Room** | Practises by voice | Plays the bank manager, then coaches each answer using her real figures |
| **Akka Network** | Agrees to be introduced | Matches a woman in the same trade who already got a loan and drafts the introduction |

## How a message flows

```
voice note ─► Sarvam Saaras (speech to Telugu text)
                 │
                 ▼
        Gemini: extraction only ──► JSON (what was said, with the quoted words)
                 │
                 ▼
        Python: all arithmetic, ledger, scheme rules, loan maths      ◄── SQLite
                 │
                 ▼
        Gemini: phrases the computed facts in simple Telugu
                 │
                 ▼
        Number guard: every number in the reply must be a computed one
                 │                (else rewrite once, else fixed template)
                 ▼
        Sarvam Bulbul (Telugu speech) ─► voice reply + text + buttons
```

The founder's side is a WhatsApp-style web chat. The backend is channel-agnostic, so the same conversation
logic can sit behind the WhatsApp Cloud API later.

## Technology

- **Backend:** Python 3.14, FastAPI, SQLite (standard library), httpx.
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS.
- **Speech:** Sarvam AI `saaras:v4` (speech to text) and `bulbul:v4-flash` (text to speech, with a second
  voice for the bank manager).
- **Language model:** Google Gemini over REST, with a fallback chain (`gemini-3.5-flash-lite` →
  `gemini-3.1-flash-lite` → `gemini-3.6-flash`) for understanding and all writing, and `gemini-3.6-flash`
  for reading photos of bills.

## Run it

Prerequisites: Python 3.12+, Node 20+, a Sarvam AI key and a Gemini API key.

```bash
cp .env.example .env            # then put your two keys in .env

cd backend
python -m venv .venv
./.venv/Scripts/python -m pip install -r requirements.txt        # macOS/Linux: ./.venv/bin/python
./.venv/Scripts/python -m uvicorn app.main:app --port 8787

cd ../frontend                  # in a second terminal
npm install
npm run dev                     # open http://localhost:5173
```

In the app, open the **Trust** tab and choose **Load sample data** to get six weeks of invented records for
"Lakshmi", a home tailor in Siddipet. Then try the shortcuts above the message box, or speak in Telugu.

To serve everything from one port, run `npm run build` in `frontend/`; the API then serves the built app at
http://localhost:8787.

## Tests and evidence

| Command | What it checks |
|---|---|
| `cd backend && ./.venv/Scripts/python -m pytest -q` | 43 offline tests: ledger maths, scheme rules, number guard, conversation flows, HTTP API |
| `cd frontend && npm test` | 5 interface tests against an in-memory API |
| `cd frontend && npm run check:print` | The Passport really prints (real Chrome, print media, PDF page count) |
| `cd backend && ./.venv/Scripts/python -m tests.eval_extraction` | Live accuracy of the understanding step on 27 held-out Telugu sentences |
| `cd backend && ./.venv/Scripts/python -m tests.live_chat tests/sample_te.mp3` | Full walk-through against the running server and the real AI services |

On 12 December 2026 the extraction check passed 27 of 27 cases in a single run. That set is small, was
written by the developers and is typed text, so it measures understanding of clean Telugu, not recognition
of real speech. `tests/sample_te.mp3` is a synthetic voice (made with the same text-to-speech service), so
recognition of real voices, accents and noisy rooms is **not yet measured**.

## Responsible AI and privacy

- **The model extracts and phrases; code calculates.** Totals, margins, instalments, averages and verdicts
  come from `backend/app/ledger.py`, never from the model.
- **Number guard** (`guard.py`, `phrasing.py`). A generated reply is spoken only if every number in it matches
  a computed figure. Otherwise it is rewritten once and then replaced by a fixed Telugu template. The Trust tab
  shows the live counts. The guard checks digits, not numbers spelled out in words, so the prompt also requires
  digits.
- **Read-back and evidence.** Every entry is read back for a yes or no, stays marked unconfirmed until then,
  and keeps the words it was extracted from.
- **Eligibility is rule code, not model output** (`schemes.py`). Each result carries its reasons, what still
  has to be confirmed, the official source and the date it was checked. Unknown answers are reported as
  "needs checking", not guessed.
- **No score and no promise.** Nammakam does not rate creditworthiness and tells her the lender decides.
- **Data minimisation and consent.** Aadhaar, PAN and bank numbers are never requested. Her details are
  shared for an introduction only after she agrees, and each answer is logged. "Delete all data" removes
  messages, voice notes, photos, records and profile.

## Data sources

Scheme rules were checked against these official pages on 12 December 2026. They change; re-verify before
relying on them.

| Scheme | Source |
|---|---|
| Pradhan Mantri MUDRA Yojana | https://financialservices.gov.in/pradhan-mantri-mudra-yojana-pmmy |
| PM Vishwakarma | https://pmvishwakarma.gov.in/ |
| PM SVANidhi | https://pmsvanidhi.mohua.gov.in/ |
| PMEGP | https://www.kviconline.gov.in/pmegpeportal/jsp/FAQ.jsp |
| Stree Nidhi (Telangana, Andhra Pradesh) | https://streenidhi.telangana.gov.in/SNTG/UI/Home.aspx, https://www.sthreenidhi.ap.gov.in/SNBank/UI/Home.aspx |
| Udyam Registration | https://udyamregistration.gov.in/ |

Stand-Up India is left out: it starts at ₹10 lakh for new enterprises only, and its current status could not
be confirmed from an official page.

## What is real and what is sample

- **Real:** speech recognition, extraction, ledger maths, product costing, decision test, reminders, scheme
  rules, Passport documents, rehearsal coaching, consent log, data deletion.
- **Sample, and labelled so in the app:** the "Lakshmi" ledger (`demo.py`) and the Akka directory
  (`akka.py`). A real Akka Network needs consented profiles from self-help-group federations.

## Known limits

- Not yet tested with real founders or with real recorded speech. This is the first thing to do next.
- The Telugu wording in `backend/app/te.py` and the prompts needs review by more native speakers.
- The decision test uses rule-of-thumb thresholds (payback within 12 or 24 months, instalment within 40% or
  60% of surplus) and an assumed 12% interest rate. They are stated as assumptions wherever shown.
- Monthly figures are 30-day averages over the recorded period; a few weeks of data is a short basis.
- Voice notes are limited to about 28 seconds (the speech API's limit for immediate transcription).
- There is no login. The browser holds an unguessable conversation id. A deployment would tie the
  conversation to a verified WhatsApp number.
- The Gemini key in use is rate-limited, so several quick messages in a row can be slow. Model response
  times also vary a lot (one call took 44 seconds in testing), so a slow model is abandoned after 30 seconds
  for the next one in the chain.
- The printed Passport is checked in headless Chrome (`npm run check:print`: five A4 pages), not yet on
  paper or in other browsers.

## Layout

```
backend/app/
  main.py           HTTP API
  conversation.py   one message in, replies out (buttons, open questions, intents)
  nlu.py            understanding: small schemas, one task each    nlu_prompts.py  prompt texts
  ledger.py         all arithmetic (pure functions)                insights.py     weekly brief, next action
  schemes.py        eligibility rules with sources                 passport.py     bank-facing documents
  rehearsal.py      bank-interview practice                        akka.py         introductions (sample data)
  phrasing.py       Telugu phrasing behind the number guard        guard.py        the number guard
  te.py             every fixed Telugu string                      store.py        SQLite
  ai/               Gemini and Sarvam clients                      demo.py         sample ledger
backend/tests/      offline tests, plus live evaluation scripts
frontend/src/       React app: chat (founder's view) and records panel (helper's and banker's view)
```
