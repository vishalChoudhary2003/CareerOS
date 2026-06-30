"""
CareerOS — Communication Engine
Data Models (Sprint 3.1)

CTO changes applied:
- C4: body → plain_text + optional html_body
- C5: date-based log path (storage/logs/YYYY/MM/DD.json)
- Extra: EmailMetadata for Sprint 7 gold mine
- Extra: dual rate limit (daily + hourly)
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

class OAuthCredentials(BaseModel):
    access_token: str
    refresh_token: str
    token_expiry: datetime
    scopes: list[str]
    client_id: str
    client_email: str  # The authenticated Gmail address


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

class EmailMetadata(BaseModel):
    """
    Rich context stored alongside every email.
    Sprint 7 gold mine — do not remove fields.
    """
    company: Optional[str] = None
    recruiter_name: Optional[str] = None
    job_id: Optional[str] = None
    resume_version: Optional[str] = None
    ats_score: Optional[float] = None
    email_version: Optional[str] = None        # e.g. "v1", "v2" for A/B tracking
    thread_id: Optional[str] = None            # Gmail thread ID for reply tracking


class EmailMessage(BaseModel):
    to: EmailStr
    subject: str
    plain_text: str                            # CTO C4: was `body`
    html_body: Optional[str] = None           # CTO C4: future HTML templates
    from_email: Optional[str] = None          # Derived from OAuthCredentials at send time
    metadata: Optional[EmailMetadata] = None  # Sprint 7 metadata
    created_at: datetime = datetime.now()


# ---------------------------------------------------------------------------
# Send records & logging
# ---------------------------------------------------------------------------

class SendRecord(BaseModel):
    message_id: str           # Gmail API message ID
    to: EmailStr
    subject: str
    sent_at: datetime
    approved_by: str = "human"   # ALWAYS "human" — AI can never approve sends


class SendLog(BaseModel):
    date: str                 # YYYY-MM-DD — one log file per day
    records: list[SendRecord] = []


# ---------------------------------------------------------------------------
# Rate limiting  (CTO C3: dual limit — daily + hourly)
# ---------------------------------------------------------------------------

class RateLimitState(BaseModel):
    date: str                 # YYYY-MM-DD
    hour: int                 # 0–23
    daily_count: int = 0
    hourly_count: int = 0
    daily_limit: int = 10     # Hard cap — never AI-configurable
    hourly_limit: int = 2     # CTO C3: anti-spam guard
