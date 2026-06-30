# CareerOS — Decision Log (Sprint 3.1)

---

## DL-031-001 — Module location: `backend/communication/`

**Decision:** Place communication module under `backend/` (not project root).

**Reason:** CTO mandatory change C1. All backend modules live inside `backend/` for architectural consistency.

**Alternative considered:** `communication/` at root (original proposal).

**Status:** Implemented.

---

## DL-031-002 — Encryption key: `CAREEROS_MASTER_KEY` from `.env`

**Decision:** Use Fernet symmetric encryption with key loaded from `CAREEROS_MASTER_KEY` environment variable.

**Reason:** CTO mandatory change C2. Machine-local secrets (e.g. derived from hostname or hardware ID) are unreliable across Windows/Linux/Mac and cannot be backed up. An explicit env var is cross-platform, backupable, and predictable.

**Key generation:** `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`

**Token file permissions:** chmod 600 (owner read/write only) enforced at write time.

**Status:** Implemented. Token store raises `TokenStoreError` with setup instructions if key is missing.

---

## DL-031-003 — Dual rate limiting: 10/day + 2/hour

**Decision:** Enforce two independent rate limits simultaneously.

**Reason:** CTO mandatory change C3. Daily limit alone is insufficient — burst sends (10 emails in 10 minutes) trigger spam detection. Hourly limit (2/hour) ensures natural-looking send cadence.

**Limits:**
- `DAILY_LIMIT = 10` (resets at midnight UTC)
- `HOURLY_LIMIT = 2` (resets each clock hour)

**Both are constants in `rate_limiter.py`. AI cannot change them.**

**Status:** Implemented. Both limits enforced before every send. `check_and_increment()` checks daily first, then hourly.

---

## DL-031-004 — Email body: `plain_text` + optional `html_body`

**Decision:** Replace single `body: str` field with `plain_text: str` + `html_body: Optional[str]`.

**Reason:** CTO mandatory change C4. Sprint 3.2 will introduce HTML email templates. Changing the model later would require migration. Forward-compatible now.

**MIME behaviour:**
- `html_body=None` → `text/plain` MIME message
- `html_body` provided → `multipart/alternative` with both parts

**Status:** Implemented. `email_sender.build_mime_message()` handles both cases.

---

## DL-031-005 — Date-based log storage: `storage/logs/YYYY/MM/DD.json`

**Decision:** One JSON file per day. Path: `storage/logs/{year}/{month:02d}/{day:02d}.json`.

**Reason:** CTO mandatory change C5. A single `send_log.json` will become a large, slow-to-search file over time. Date-based sharding enables fast lookup (open one file, not the whole log), clean archiving, and no unbounded growth.

**Status:** Implemented. `rate_limiter._log_path()` constructs the path. `record_send()` creates parent directories automatically.

---

## DL-031-006 — Duplicate send prevention: 60-second window

**Decision:** Reject sends where the same recipient + subject appear in the current day's log within the last 60 seconds.

**Reason:** CTO extra requirement. Accidental double-sends happen (double-clicking, CLI retry). 60-second window catches them without blocking intentional follow-up emails.

**Comparison:** Case-insensitive on both recipient and subject.

**Status:** Implemented in `rate_limiter.check_duplicate()`. Called in `send_test_email.run_send_test()` before rate limit check.

---

## DL-031-007 — Email metadata model

**Decision:** Add `EmailMetadata` Pydantic model with fields: `company`, `recruiter_name`, `job_id`, `resume_version`, `ats_score`, `email_version`, `thread_id`. Attached as optional field on `EmailMessage`.

**Reason:** CTO extra requirement. Sprint 3.1 sends are simple, but Sprint 7 will need per-email context for reply tracking, recruiter analytics, and A/B testing. Adding the schema now costs nothing and avoids a breaking migration later.

**Sprint 3.1 usage:** All fields optional. None required. Shown in preview if present.

**Status:** Model defined. Preview displays populated fields.

---

## DL-031-008 — CLI namespace: `communication` (not `comm`)

**Decision:** CLI entry point uses subcommand `communication`, not the abbreviated `comm`.

**Reason:** CTO requirement. Full name is more readable and professional. CareerOS is a product, not a shell alias.

**Commands:**
- `careeros communication login`
- `careeros communication send-test`
- `careeros communication status`
- `careeros communication logout`

**Status:** Implemented.

---

## DL-031-009 — No AI usage in Sprint 3.1

**Decision:** Zero Anthropic API calls in this sprint.

**Reason:** Sprint 3.1 is infrastructure only. OAuth, token storage, Gmail API, rate limiting, approval — all deterministic. AI adds no value here and would violate the architecture rule "Use AI only where it creates measurable value."

**Status:** Confirmed. No Anthropic imports anywhere in `backend/communication/`.

---

## DL-031-010 — Human approval is mandatory and unbypassable

**Decision:** `approval_prompt.prompt_for_approval()` must return `True` before any email is sent. Default is `False`. AI cannot call this function.

**Reason:** Core CareerOS constraint. Students must review every email before it reaches a recruiter. A mistaken or poorly-worded cold email causes real career damage.

**Implementation detail:** `approved_by` field on `SendRecord` is hardcoded to `"human"`. There is no code path that sets it to anything else.

**Status:** Enforced. Counter rollback implemented for cases where approval is denied after rate limit was incremented.

---

## DL-031-011 — Version tagging: v0.3.1

**Decision:** Sprint 3.1 = `v0.3.1`. GitHub tag created after real-machine verification.

**Reason:** CTO strategic suggestion. Versioned tags enable rollback, clean releases, and portfolio-quality GitHub history.

**Version scheme:**
- Sprint 1 → v0.1.x
- Sprint 2 → v0.2.x
- Sprint 3.1 → v0.3.1
- Sprint 3.2 → v0.3.2

**Status:** Agreed. Tag to be created after Vishal verifies on real machine.
