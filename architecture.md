# Groww App Reviews Analyzer — Architecture

## Problem Statement

Transform recent App Store / Play Store reviews into a one-page weekly pulse containing top themes, real user quotes, and three action ideas. Deliver it as a drafted email to yourself.

---

## Tech Stack

| Layer | Choice | Reason |
|---|---|---|
| Language | Python 3.11+ | Broad library ecosystem, easy scripting |
| LLM Provider | Groq (LLaMA 3 / Mixtral) | Fast inference, free tier, JSON mode |
| Email Delivery | SMTP via `smtplib` or Gmail API | No external SaaS dependency |
| Data Format | CSV / JSON | Portable, auditable, no login required |
| Testing | `pytest` + `pytest-mock` | Standard Python test runner |
| Env Secrets | `python-dotenv` (.env file) | Keeps keys out of source code |
| Backend API | FastAPI | Async, auto-docs, easy to call from UI |
| Frontend | React (Vite) + Tailwind CSS | Fast dev setup, component-based UI |

---

## Key Constraints (Non-Negotiable)

- **No scraping behind authentication** — only public review exports (e.g., google-play-scraper public endpoint, App Store RSS feed)
- **Maximum 5 themes** — LLM must be prompted to return exactly 3–5
- **Note word count ≤ 250 words** — enforced programmatically after generation
- **Zero PII in any artifact** — no usernames, reviewer IDs, emails, or device identifiers in CSV, note, or email
- **Review window** — last 8–12 weeks only (filter applied before any LLM call)

---

## Repository Structure

```
Groww App Reviews Analyzer/
│
├── architecture.md              ← this file
├── README.md
├── requirements.txt
├── .env.example                 ← template for secrets (never commit .env)
│
├── data/
│   ├── raw/                     ← original downloaded review files (gitignored)
│   └── samples/                 ← redacted sample CSVs committed to repo
│
├── output/
│   ├── notes/                   ← generated weekly note files (.md / .pdf)
│   └── emails/                  ← saved email drafts (.txt / .eml)
│
├── phase1_data_ingestion/
│   ├── __init__.py
│   ├── ingestion.py             ← load & parse reviews from CSV/JSON
│   ├── models.py                ← Review dataclass / schema
│   ├── validators.py            ← PII scrub, date window filter, field checks
│   └── tests/
│       ├── __init__.py
│       ├── test_ingestion.py
│       ├── test_models.py
│       └── test_validators.py
│
├── phase2_theme_analysis/
│   ├── __init__.py
│   ├── groq_client.py           ← Groq API wrapper (single responsibility)
│   ├── theme_generator.py       ← ask LLM to produce 3-5 theme labels
│   ├── theme_grouper.py         ← assign each review to a theme
│   └── tests/
│       ├── __init__.py
│       ├── fixtures/
│       │   └── sample_reviews.json
│       ├── test_groq_client.py
│       ├── test_theme_generator.py
│       └── test_theme_grouper.py
│
├── phase3_note_generation/
│   ├── __init__.py
│   ├── quote_selector.py        ← pick 3 representative quotes (no PII)
│   ├── action_generator.py      ← ask LLM for 3 action ideas from themes
│   ├── note_builder.py          ← assemble final one-pager, enforce ≤250 words
│   └── tests/
│       ├── __init__.py
│       ├── test_quote_selector.py
│       ├── test_action_generator.py
│       └── test_note_builder.py
│
├── phase4_email_delivery/
│   ├── __init__.py
│   ├── email_drafter.py         ← render note into email body (HTML + plain text)
│   ├── email_sender.py          ← SMTP send / save draft to file
│   └── tests/
│       ├── __init__.py
│       ├── test_email_drafter.py
│       └── test_email_sender.py
│
├── phase5_integration/
│   ├── __init__.py
│   ├── pipeline.py              ← orchestrates phases 1-4 end-to-end
│   ├── config.py                ← central config (date window, theme count, etc.)
│   └── tests/
│       ├── __init__.py
│       └── test_pipeline.py
│
└── phase6_frontend/
    ├── api/                     ← FastAPI backend (serves UI + exposes pipeline)
    │   ├── __init__.py
    │   ├── main.py              ← FastAPI app entry point
    │   ├── routes/
    │   │   ├── __init__.py
    │   │   ├── pipeline.py      ← POST /run  POST /send-email  GET /status
    │   │   └── history.py       ← GET /history  GET /history/{run_id}
    │   ├── schemas.py           ← Pydantic request/response models
    │   └── tests/
    │       ├── __init__.py
    │       ├── test_pipeline_routes.py
    │       └── test_history_routes.py
    │
    └── ui/                      ← React + Vite frontend
        ├── index.html
        ├── vite.config.js
        ├── package.json
        ├── tailwind.config.js
        └── src/
            ├── main.jsx
            ├── App.jsx
            ├── components/
            │   ├── UploadReviews.jsx    ← CSV/JSON file picker + upload
            │   ├── ThemeCard.jsx        ← displays one theme + supporting quotes
            │   ├── NotePreview.jsx      ← rendered markdown weekly note
            │   ├── ActionList.jsx       ← 3 action ideas display
            │   └── SendEmailButton.jsx  ← manual send trigger + status toast
            └── tests/
                ├── UploadReviews.test.jsx
                ├── ThemeCard.test.jsx
                ├── NotePreview.test.jsx
                └── SendEmailButton.test.jsx
```

---

## Phase-by-Phase Breakdown

---

### Phase 1 — Data Ingestion

**Goal:** Load raw review exports, enforce the date window, strip PII, and produce a clean list of `Review` objects for downstream phases.

**Folder:** `phase1_data_ingestion/`

#### Modules

| File | Responsibility |
|---|---|
| `models.py` | Define `Review` dataclass: `rating (int)`, `title (str)`, `text (str)`, `date (date)`, `source (str: "playstore"/"appstore")` |
| `ingestion.py` | `load_reviews(path) → list[Review]` — accepts `.csv` or `.json`, maps columns to `Review` fields |
| `validators.py` | `filter_by_date_window(reviews, weeks=10) → list[Review]`, `strip_pii(review) → Review`, `validate_schema(review) → bool` |

#### Rules

- `load_reviews` must NOT raise on missing optional columns (title may be absent in some exports)
- `strip_pii` must remove any field value matching email regex, phone regex, or containing the word "username"
- Date window default = 10 weeks; configurable via `phase5_integration/config.py`
- Reviews with empty `text` after PII strip are discarded
- Source files stay in `data/raw/` and are never modified

#### Test Cases — `phase1_data_ingestion/tests/`

| Test file | Test cases |
|---|---|
| `test_models.py` | Valid Review creation; missing optional fields default correctly; rating outside 1–5 raises ValueError |
| `test_ingestion.py` | Load valid CSV → correct Review count; Load valid JSON → correct Review count; Missing required column raises clear error; Empty file returns empty list; Mixed date formats parsed correctly |
| `test_validators.py` | Review older than window is filtered out; Review inside window is retained; Email in text is stripped; Phone number in text is stripped; Review with empty text after PII strip is dropped; Valid review passes validate_schema |

---

### Phase 2 — Theme Analysis

**Goal:** Use Groq LLM to generate 3–5 theme labels from the review corpus, then assign every review to one theme.

**Folder:** `phase2_theme_analysis/`

#### Modules

| File | Responsibility |
|---|---|
| `groq_client.py` | Thin wrapper: `chat_complete(messages, model, json_mode) → str`. Reads `GROQ_API_KEY` from env. Raises `GroqAPIError` on non-200. |
| `theme_generator.py` | `generate_themes(reviews) → list[Theme]` — builds prompt, calls Groq, parses JSON response with exactly 3–5 themes |
| `theme_grouper.py` | `assign_themes(reviews, themes) → list[ReviewWithTheme]` — second LLM call (or embedding similarity) assigns each review to the closest theme |

#### `Theme` schema (JSON from LLM)

```json
{
  "themes": [
    {
      "id": "T1",
      "label": "Login & Auth Issues",
      "description": "25 words max",
      "supporting_reviews": [
        { "rating": 2, "text": "App keeps logging me out every time I open it." },
        { "rating": 1, "text": "OTP never arrives, can't get in for days." },
        { "rating": 3, "text": "Login works but takes forever to verify." }
      ]
    },
    {
      "id": "T2",
      "label": "Slow Performance",
      "description": "25 words max",
      "supporting_reviews": [
        { "rating": 2, "text": "Portfolio page takes 10 seconds to load every time." }
      ]
    }
  ]
}
```

> `supporting_reviews` contains **verbatim, PII-stripped review snippets** (max 3 per theme) that best illustrate the theme. The LLM selects these from the reviews passed in the prompt. They are used in the UI's `ThemeCard` and in `quote_selector.py` as the candidate pool for the weekly note quotes. Only `rating` and `text` are stored — no dates, IDs, or usernames.

#### Rules

- Prompt must instruct LLM: *"Return ONLY valid JSON. Generate between 3 and 5 themes. No more, no less."*
- Each theme must include 1–3 `supporting_reviews` (chosen by the LLM from the reviews in the prompt); if absent or empty the theme is treated as invalid and triggers a retry
- `supporting_reviews` items contain only `rating` and `text` — the prompt explicitly forbids including any other field
- `strip_pii` is applied to every `supporting_review.text` immediately after the LLM response is parsed, before the `Theme` object is returned
- If LLM returns fewer than 3 or more than 5 themes, retry once with a stricter prompt; if still invalid, raise `ThemeCountError`
- `groq_client.py` must be mockable — no real API calls during tests
- `assign_themes` must guarantee every review gets a theme (fallback: assign to the highest-rated theme)
- Theme labels must be ≤ 5 words each

#### Test Cases — `phase2_theme_analysis/tests/`

| Test file | Test cases |
|---|---|
| `test_groq_client.py` | Successful response returns parsed string; HTTP 401 raises GroqAPIError; HTTP 429 raises GroqAPIError with rate-limit message; Timeout raises GroqAPIError |
| `test_theme_generator.py` | Valid LLM response with 4 themes parsed correctly; Response with 6 themes triggers retry; Response with 2 themes triggers retry; Two consecutive bad responses raise ThemeCountError; Theme labels truncated/validated to ≤5 words; Theme with missing supporting_reviews triggers retry; PII in supporting_review.text is stripped after parse; supporting_reviews capped at 3 per theme |
| `test_theme_grouper.py` | Every review in output has a theme_id; theme_id matches one of the generated theme IDs; Review with ambiguous text gets assigned (not dropped); Empty review list returns empty list |

---

### Phase 3 — Note Generation

**Goal:** Produce a ≤250-word, scannable weekly one-pager: top 3 themes (by volume), 3 user quotes, 3 action ideas.

**Folder:** `phase3_note_generation/`

#### Modules

| File | Responsibility |
|---|---|
| `quote_selector.py` | `select_quotes(themes, n=3) → list[str]` — picks the best `supporting_review.text` from each top theme; strips PII; truncates to 40 words |
| `action_generator.py` | `generate_actions(themes) → list[str]` — Groq call: given theme labels + descriptions, return exactly 3 action ideas |
| `note_builder.py` | `build_note(themes, quotes, actions) → str` — assembles Markdown note; calls `word_count()`, truncates if > 250 words |

#### Note Template

```
## Weekly App Pulse — {week_ending}

### Top Themes
1. **{theme1}** — {N} reviews
2. **{theme2}** — {N} reviews
3. **{theme3}** — {N} reviews

### What Users Are Saying
> "{quote1}"
> "{quote2}"
> "{quote3}"

### 3 Things to Consider
- {action1}
- {action2}
- {action3}
```

#### Rules

- `select_quotes` must call `strip_pii` from Phase 1 on every quote before returning
- Quotes are selected from the top 3 themes only (one per theme)
- `generate_actions` prompt must say: *"Return ONLY a JSON array of exactly 3 strings."*
- `build_note` must count words after assembly; if > 250, truncate action ideas first, then theme descriptions
- Output saved to `output/notes/pulse_YYYY-MM-DD.md`

#### Test Cases — `phase3_note_generation/tests/`

| Test file | Test cases |
|---|---|
| `test_quote_selector.py` | Returns exactly 3 quotes for 3+ themes; PII stripped from quote before return; Quote longer than 40 words is truncated; Returns fewer quotes if fewer than 3 themes available |
| `test_action_generator.py` | Valid LLM response with 3 actions parsed correctly; LLM returning 2 or 4 actions raises ActionCountError; Actions are plain strings (no markdown bullets in raw value) |
| `test_note_builder.py` | Assembled note is valid Markdown; Word count ≤ 250; Note contains all 3 sections (themes, quotes, actions); Truncation triggers when mock returns >250-word content; Output file written to correct path |

---

### Phase 4 — Email Delivery

**Goal:** Render the weekly note into an email body and either send it via SMTP or save it as a `.eml` draft.

**Folder:** `phase4_email_delivery/`

#### Modules

| File | Responsibility |
|---|---|
| `email_drafter.py` | `draft_email(note_md) → EmailMessage` — renders note as plain text + basic HTML; sets Subject, From, To from config |
| `email_sender.py` | `send_email(msg) → None` — SMTP send; `save_draft(msg, path) → None` — write `.eml` to `output/emails/` |

#### Email Config (from `.env`)

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASS=app-password
EMAIL_FROM=you@gmail.com
EMAIL_TO=you@gmail.com        # send to yourself / alias
```

#### Rules

- Subject line format: `Weekly App Pulse — w/e {YYYY-MM-DD}`
- Email body must be both `text/plain` and `text/html` (multipart/alternative)
- `send_email` must log success/failure but never raise to the pipeline (fail-safe)
- `save_draft` is always called before `send_email` so there is always a local copy
- No review text, quote, or note content may contain PII — enforced by prior phases, but `email_drafter` runs one final regex check and raises `PIILeakError` if detected

#### Test Cases — `phase4_email_delivery/tests/`

| Test file | Test cases |
|---|---|
| `test_email_drafter.py` | EmailMessage has correct Subject format; Contains both text/plain and text/html parts; From/To headers set from config; Note content appears in body; PIILeakError raised when email/phone found in body |
| `test_email_sender.py` | save_draft writes file to correct path with .eml extension; send_email calls SMTP login and sendmail; SMTP failure is logged but does not raise; Draft saved before send attempt |

---

### Phase 5 — Integration & Pipeline

**Goal:** Wire phases 1–4 into a single callable pipeline. Provide a CLI entry point.

**Folder:** `phase5_integration/`

#### Modules

| File | Responsibility |
|---|---|
| `config.py` | Central config dataclass: `review_weeks`, `max_themes`, `note_max_words`, `groq_model`, paths |
| `pipeline.py` | `run_pipeline(config, reviews_path) → PipelineResult` — orchestrates all phases in order, returns structured result |

#### CLI Usage

```bash
python -m phase5_integration.pipeline \
  --reviews data/raw/groww_reviews.csv \
  --weeks 10 \
  --send-email          # optional; omit to only save draft
```

#### Rules

- Pipeline is deterministic given the same input CSV and Groq responses
- Each phase result is logged at INFO level
- Pipeline exits with code 0 on success, 1 on any unrecoverable error
- `PipelineResult` contains: `themes`, `note_path`, `email_draft_path`, `word_count`, `review_count`

#### Test Cases — `phase5_integration/tests/`

| Test file | Test cases |
|---|---|
| `test_pipeline.py` | Full pipeline with mocked Groq and SMTP produces PipelineResult; Missing reviews file exits with code 1; ThemeCountError in Phase 2 halts pipeline and logs error; Note word count in result matches actual file; Email draft path in result points to existing file; Pipeline with `send_email=False` skips SMTP call |

---

### Phase 6 — Frontend UI

**Goal:** Provide a browser-based dashboard where a user can upload reviews, watch the pipeline run, inspect themes with their supporting quotes, preview the weekly note, and manually trigger an email send — all without touching the CLI.

**Folder:** `phase6_frontend/`

#### Architecture

```
Browser (React/Vite)
      │  HTTP / JSON
      ▼
FastAPI  (phase6_frontend/api/)
      │  Python function calls
      ▼
phase5_integration/pipeline.py   (existing pipeline, unchanged)
```

The FastAPI server is a thin HTTP wrapper around the existing pipeline. It does **not** duplicate any business logic.

---

#### Backend API — `phase6_frontend/api/`

| File | Responsibility |
|---|---|
| `main.py` | Create FastAPI app, register routers, configure CORS for local dev |
| `schemas.py` | Pydantic models: `RunRequest`, `RunResponse`, `ThemeOut`, `NoteOut`, `SendEmailRequest`, `HistoryEntry` |
| `routes/pipeline.py` | `POST /api/run` — accepts uploaded CSV/JSON, runs pipeline, returns `RunResponse`; `POST /api/send-email` — triggers email send for a completed run; `GET /api/status/{run_id}` — poll run progress |
| `routes/history.py` | `GET /api/history` — list past runs (date, review count, theme count, note path); `GET /api/history/{run_id}` — full result for one past run |

#### API Contracts

```
POST /api/run
  Body: multipart/form-data  { file: reviews.csv, weeks: int }
  Response 202: { run_id: str, status: "running" }

GET /api/status/{run_id}
  Response 200: { run_id, status: "running"|"done"|"error", progress_pct: int, result?: RunResponse }

RunResponse {
  run_id, week_ending, review_count, themes: ThemeOut[], note_md, note_path, word_count
}

ThemeOut {
  id, label, description, review_count,
  supporting_reviews: [ { rating, text } ]   ← same schema as Phase 2
}

POST /api/send-email
  Body: { run_id: str, recipient_override?: str }
  Response 200: { status: "sent"|"draft_saved", draft_path: str }

GET /api/history
  Response 200: [ { run_id, week_ending, review_count, theme_count, note_path } ]
```

#### Frontend Pages / Views — `phase6_frontend/ui/src/`

| View | What it shows |
|---|---|
| **Upload** | File picker (CSV/JSON), week-window selector (8–12), "Run Analysis" button |
| **Progress** | Spinner + step indicators (Ingestion → Themes → Note → Ready); polls `GET /api/status/{run_id}` every 2 s |
| **Results** | Theme cards (label, description, review count, 1–3 supporting quotes); Note preview (rendered Markdown); Action ideas list |
| **Send Email** | Recipient field (pre-filled from env), "Send Now" button, success/error toast |
| **History** | Table of past runs; click any row to re-open its Results view |

#### Key Frontend Rules

- The UI calls only the FastAPI backend — it never calls Groq or SMTP directly
- `ThemeCard` renders `supporting_reviews` as a collapsible list of blockquotes (collapsed by default, expand on click)
- File upload accepts `.csv` and `.json` only; client-side validation rejects other types before sending
- "Send Now" button is disabled until the pipeline run reaches `status: "done"`
- All API calls go through a single `api.js` module — no fetch calls scattered in components
- No user data is stored in localStorage or cookies

#### Backend Rules

- `POST /api/run` runs the pipeline in a background thread (`asyncio.to_thread`) so the HTTP response returns immediately with `run_id`
- Run state is kept in an in-memory dict keyed by `run_id` (UUID4); persisted to `output/runs/{run_id}.json` for history
- CORS is restricted to `http://localhost:5173` (Vite dev) and the production origin
- The API server reads the same `.env` as the pipeline — no separate config

#### Test Cases — `phase6_frontend/api/tests/`

| Test file | Test cases |
|---|---|
| `test_pipeline_routes.py` | POST /api/run with valid CSV returns 202 with run_id; POST /api/run with invalid file type returns 422; GET /api/status returns "running" while pipeline thread active; GET /api/status returns "done" with full RunResponse after completion; GET /api/status returns 404 for unknown run_id; POST /api/send-email returns "sent" when SMTP mock succeeds; POST /api/send-email returns "draft_saved" when SMTP mock fails |
| `test_history_routes.py` | GET /api/history returns list of past runs; GET /api/history/{run_id} returns full result; GET /api/history/{run_id} returns 404 for unknown id |

#### Test Cases — `phase6_frontend/ui/src/tests/`

| Test file | Test cases |
|---|---|
| `UploadReviews.test.jsx` | Renders file input and week selector; Rejects non-CSV/JSON files; Calls onSubmit with file and weeks on form submit |
| `ThemeCard.test.jsx` | Renders label, description, review count; supporting_reviews collapsed by default; Expands on click; Renders correct number of quote blockquotes |
| `NotePreview.test.jsx` | Renders Markdown as HTML; Word count badge shows correct count; "Copy" button copies note text to clipboard |
| `SendEmailButton.test.jsx` | Button disabled when status != "done"; Calls POST /api/send-email on click; Shows success toast on "sent" response; Shows error toast on failure |

---

## Data Flow Diagram

```
Browser Upload  ──or──  CLI flag
      │                     │
      ▼                     ▼
[Phase 6 API]  POST /api/run  (background thread)
      │
      ▼
Raw CSV/JSON
      │
      ▼
[Phase 1] load_reviews → filter_by_date_window → strip_pii
      │
      ▼  list[Review]
[Phase 2] generate_themes (Groq)          ← themes include supporting_reviews
              └─ strip_pii(supporting_reviews)
          → assign_themes (Groq)
      │
      ▼  list[ReviewWithTheme], list[Theme + supporting_reviews]
[Phase 3] select_quotes (from supporting_reviews) → generate_actions (Groq) → build_note
      │
      ▼  note.md  (output/notes/)
[Phase 4] draft_email → save_draft → send_email (SMTP)
      │                                    ▲
      ▼  pulse.eml  (output/emails/)       │
[Phase 6 API]  GET /api/status  ──────     │
[Phase 6 UI ]  Results view               │
               SendEmailButton  ──── POST /api/send-email
```

---

## Environment Variables (`.env.example`)

```dotenv
# Groq
GROQ_API_KEY=gsk_...
GROQ_MODEL=llama3-8b-8192          # or mixtral-8x7b-32768

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=you@gmail.com
SMTP_PASS=your-app-password
EMAIL_FROM=you@gmail.com
EMAIL_TO=you@gmail.com

# Pipeline defaults (override per run via CLI flags)
REVIEW_WEEKS=10
MAX_THEMES=5
NOTE_MAX_WORDS=250

# Frontend API server
API_HOST=0.0.0.0
API_PORT=8000
UI_ORIGIN=http://localhost:5173     # Vite dev server; change for production
```

---

## Development Rules

1. **One module, one responsibility** — no module imports from a later phase (Phase 1 never imports Phase 2)
2. **All LLM calls go through `groq_client.py`** — never call Groq directly from business logic
3. **Tests must not call real APIs** — mock `groq_client.chat_complete` and `smtplib.SMTP` in all tests
4. **PII strip is applied at ingestion AND at email draft** — belt-and-suspenders
5. **No hardcoded secrets** — all credentials loaded from `.env` via `python-dotenv`
6. **Word count is enforced in code, not trusted from LLM** — always recount after assembly
7. **All output files include the week-ending date in the filename** — `pulse_2025-03-22.md`
8. **Test fixtures live inside the phase folder** — `phaseN_.../tests/fixtures/`
9. **Each phase folder is independently runnable** — no cross-phase circular imports
10. **`data/raw/` is gitignored** — only `data/samples/` (redacted) is committed
11. **Frontend never contains business logic** — all analysis stays in Python phases; React only renders and triggers
12. **All API calls from UI go through `api.js`** — no inline fetch calls in components
13. **Backend uses `asyncio.to_thread` for pipeline runs** — keeps the FastAPI event loop unblocked
14. **`output/runs/{run_id}.json`** persists every run result so the History view survives server restarts

---

## Testing Strategy

| Level | Tool | Scope |
|---|---|---|
| Unit | `pytest` + `pytest-mock` | Individual functions in isolation |
| Integration (per phase) | `pytest` with fixture CSVs | Phase boundary contracts |
| End-to-end | `phase5_integration/tests/` | Full pipeline with mocked external calls |
| API | `pytest` + `httpx` (FastAPI TestClient) | HTTP routes, request/response contracts |
| UI components | Vitest + React Testing Library | Component rendering and interaction |

Run all Python tests:
```bash
pytest --tb=short -v
```

Run a single phase:
```bash
pytest phase1_data_ingestion/tests/ -v
```

Run frontend tests:
```bash
cd phase6_frontend/ui && npm run test
```

Start the full stack locally:
```bash
# Terminal 1 — API server
uvicorn phase6_frontend.api.main:app --reload --port 8000

# Terminal 2 — Vite dev server
cd phase6_frontend/ui && npm run dev
```

---

## Theme Legend (reference for README)

| ID | Label | What it captures |
|---|---|---|
| T1 | (generated by LLM per run) | Determined from the review corpus each week |
| T2 | … | … |
| T3–T5 | … | … |

> Themes are regenerated every week and may shift. The ID column is stable within a single run only.

---

## Implementation Order

```
Phase 1  →  Phase 2  →  Phase 3  →  Phase 4  →  Phase 5  →  Phase 6
 (no ext)    (Groq)       (Groq)      (SMTP)     (CLI glue)  (FastAPI + React UI)
```

Each phase must have passing unit tests before the next phase begins.

Phase 6 can be started in parallel once Phase 5's `run_pipeline()` function signature is stable — the API is just a wrapper around it.
