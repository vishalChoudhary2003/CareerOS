# CareerOS — Communication Engine (Sprint 3.1)

## Overview

Sprint 3.1 builds the Gmail communication foundation.

No cold email generation. No reply tracking. No scheduling.
Foundation only: OAuth login, secure token storage, send a test email.

---

## Architecture

```
backend/
└── communication/
    ├── models/
    │   └── communication.py       # Pydantic models
    ├── auth/
    │   ├── oauth_flow.py          # Google OAuth 2.0 InstalledAppFlow
    │   ├── token_store.py         # Fernet encryption (CAREEROS_MASTER_KEY)
    │   └── token_refresh.py       # Auto-refresh on expiry
    ├── gmail/
    │   ├── gmail_client.py        # Authenticated Gmail API session
    │   ├── email_sender.py        # MIME build + send
    │   └── rate_limiter.py        # 10/day + 2/hour + duplicate prevention
    ├── cli/
    │   ├── comm_cli.py            # Entry point
    │   ├── approval_prompt.py     # Human approval gate
    │   └── send_test_email.py     # Sprint 3.1 smoke test
    └── storage/                   # gitignored
        ├── tokens.enc             # Encrypted OAuth tokens
        ├── rate_state.json        # Daily + hourly counters
        └── logs/
            └── YYYY/MM/DD.json    # Date-based send log
```

---

## Developer Setup

### Step 1 — Google Cloud Console

1. Go to https://console.cloud.google.com
2. Create a new project (e.g. `careeros-dev`)
3. Navigate to: APIs & Services → Library
4. Search for **Gmail API** → Enable it
5. Navigate to: APIs & Services → Credentials
6. Click **Create Credentials** → **OAuth client ID**
7. Application type: **Desktop app**
8. Name: `CareerOS CLI`
9. Download the JSON → save as `client_secrets.json` in the project root

> `client_secrets.json` is gitignored. Never commit it.

### Step 2 — OAuth Consent Screen

1. APIs & Services → OAuth consent screen
2. User Type: **External**
3. Fill in app name: `CareerOS`
4. Add your Gmail address as a **Test user**
5. Scopes: add `https://www.googleapis.com/auth/gmail.send`

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Generate Master Key

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Copy the output. Create a `.env` file in the project root:

```
CAREEROS_MASTER_KEY=<paste key here>
```

> `.env` is gitignored. Never commit it.

### Step 5 — Login

```bash
python -m backend.communication.cli.comm_cli login
```

This opens your browser for Google consent. After approving, tokens are encrypted and saved locally.

### Step 6 — Check Status

```bash
python -m backend.communication.cli.comm_cli status
```

Output shows:
- Authenticated Gmail address
- Token expiry
- Daily and hourly send counts

### Step 7 — Send Test Email

```bash
python -m backend.communication.cli.comm_cli send-test
```

You will be prompted for:
- Recipient email
- Subject
- Body (type, press Enter twice to finish)

A full preview is shown. You must type `y` to approve. Default is NO.

### Step 8 — Logout (optional)

```bash
python -m backend.communication.cli.comm_cli logout
```

Deletes encrypted tokens from disk.

---

## Rate Limits

| Limit | Value | Notes |
|-------|-------|-------|
| Daily | 10 emails | Resets at midnight UTC |
| Hourly | 2 emails | Resets each clock hour |
| Duplicate | 60 seconds | Same recipient + subject |

These limits are constants in code. They cannot be changed via CLI or AI.

---

## Security

| Item | Approach |
|------|----------|
| OAuth tokens | Fernet-encrypted, chmod 600 |
| Encryption key | `CAREEROS_MASTER_KEY` in `.env` |
| Gitignore | `storage/`, `.env`, `client_secrets.json` |
| Human approval | Required before every send — no exceptions |
| AI involvement | Zero in Sprint 3.1 |

---

## Tests

```bash
python -m pytest tests/communication/ -v
```

47 tests. All mocked. Zero real Gmail calls.

To run the optional live integration test (requires real tokens):

```bash
python -m pytest tests/communication/ -v --run-integration
```

---

## Sprint Roadmap

| Sprint | Theme | Status |
|--------|-------|--------|
| 3.1 | Gmail foundation | ✅ Complete |
| 3.2 | Cold email generator | Upcoming |
| 3.3 | Reply tracker | Upcoming |
| 3.4 | Follow-up scheduler | Upcoming |
| 3.5 | Integration | Upcoming |

---

## Version

`v0.3.1` — Sprint 3.1 verified on real machine.
