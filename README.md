# AI Email Agent

Turn natural-language tasks into structured actions and professional email drafts, then send through Gmail only after explicit confirmation.

## Overview

AI Email Agent accepts plain-English input such as *"Remind John to submit the report by Friday"*, extracts task metadata (due date, email intent), generates a draft when appropriate, and sends email via the Gmail API after user approval.

The system is intentionally conservative: parsing and generation happen automatically; sending does not.

| Capability | Description |
|---|---|
| Task parsing | Detects due dates (`tomorrow`, `by Friday`, `next week`) and email intent |
| Email generation | Produces subject/body drafts with formal or friendly tone |
| Gmail delivery | OAuth2-authenticated send through Gmail API |
| Confirmation gate | Draft preview + explicit **Confirm & Send** step |

## Architecture

```
User Input
    │
    ▼
┌─────────────┐     ┌──────────────────┐     ┌─────────────┐
│ Task Parser │ ──▶ │ Email Generator  │ ──▶ │ Gmail Client│
│  (regex +   │     │   (templates +   │     │  (OAuth2 +  │
│  datetime)  │     │   tone selection)│     │  Gmail API) │
└─────────────┘     └──────────────────┘     └─────────────┘
       │                      │                      │
       └──────────────────────┴──────────────────────┘
                              │
                         FastAPI (`/task`, `/send-email`)
                              │
                         React UI (preview + confirm)
```

**Pipeline**

1. **Parser** (`backend/task_parser.py`) — Converts free text into `{ task, due_date, email_intent }`.
2. **Generator** (`backend/email_generator.py`) — Builds `{ subject, body }` when `email_intent` is true.
3. **Gmail Client** (`backend/gmail_client.py`) — Sends mail only when `/send-email` is called with validated input.

**API surface**

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | Health check |
| `POST` | `/task` | Parse input; optionally return email draft |
| `POST` | `/send-email` | Send confirmed draft via Gmail |

## Project Structure

```
.
├── backend/
│   ├── main.py              # FastAPI application
│   ├── task_parser.py       # Natural-language task parsing
│   ├── email_generator.py   # Email draft generation
│   └── gmail_client.py      # Gmail API + OAuth2
├── frontend/                # React UI (Vite)
├── requirements.txt
└── README.md
```

## Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- Google Cloud project with Gmail API enabled

### Backend

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Place OAuth credentials at the project root (see below), then start the API:

```bash
uvicorn backend.main:app --reload
# or: uvicorn app.main:app --reload
```

API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### Frontend

```bash
cd frontend
npm install
npm run dev
```

UI: [http://localhost:5173](http://localhost:5173)

The Vite dev server proxies `/api` to `http://127.0.0.1:8000`.

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `GMAIL_CREDENTIALS_PATH` | `credentials.json` | OAuth client secrets file |
| `GMAIL_TOKEN_PATH` | `token.json` | Persisted user OAuth token |

Both files are gitignored. Do not commit credentials or tokens.

## Gmail OAuth Setup

1. Open [Google Cloud Console](https://console.cloud.google.com/).
2. Create or select a project.
3. Enable **Gmail API** (`APIs & Services → Library → Gmail API`).
4. Configure the OAuth consent screen (`APIs & Services → OAuth consent screen`).
   - User type: **External** (or Internal for Workspace)
   - Add scope: `https://www.googleapis.com/auth/gmail.send`
5. Create credentials (`APIs & Services → Credentials → Create Credentials → OAuth client ID`).
   - Application type: **Desktop app**
6. Download the JSON file and save it as `credentials.json` in the project root.
7. On first send, complete the browser OAuth flow. A `token.json` file is written locally for subsequent requests.

**Notes**

- Use a test Gmail account during development.
- If token refresh fails, delete `token.json` and re-authenticate.
- Production deployments should replace the local-server OAuth flow with a server-appropriate strategy.

## Demo Flow

1. Start the backend and frontend (see Setup).
2. Enter a task, e.g. `Remind John to submit report by Friday`.
3. Click **Parse Task**.
4. Review the parsed task, detected due date, and generated email draft.
5. Confirm the warning: *Email will be sent*.
6. Enter the recipient address and edit the draft if needed.
7. Click **Confirm & Send**.
8. Verify success feedback and the sent message in Gmail.

**Example API flow**

```bash
# Parse task
curl -X POST http://127.0.0.1:8000/task \
  -H "Content-Type: application/json" \
  -d '{"input": "Email John to submit report by Friday", "tone": "formal"}'

# Send after review (requires OAuth token)
curl -X POST http://127.0.0.1:8000/send-email \
  -H "Content-Type: application/json" \
  -d '{"to": "john@example.com", "subject": "Reminder: Report Submission by Friday", "body": "Dear John,\n\n..."}'
```

## Screenshots

> Demo recording and screenshots go here.

| View | Placeholder |
|---|---|
| Task input | `docs/screenshots/task-input.png` |
| Parsed task + draft preview | `docs/screenshots/email-preview.png` |
| Confirmation + send success | `docs/screenshots/send-success.png` |
| Demo GIF | `docs/demo.gif` |

## Design Principles

- **No auto-send** — `/task` never calls Gmail; sending requires `/send-email`.
- **No external LLM APIs** — parsing and generation use regex, datetime logic, and templates.
- **No hardcoded secrets** — credentials loaded from local files or environment variables.
- **Explicit confirmation** — the UI surfaces a send warning before delivery.

## License

MIT (or your preferred license).
