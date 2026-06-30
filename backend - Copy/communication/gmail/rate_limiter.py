"""
CareerOS — Rate Limiter (Sprint 3.1)

CTO Change 3 applied: dual rate limiting.
  - 10 emails/day  (anti-abuse)
  - 2  emails/hour (anti-spam detection)

CTO Extra: duplicate send prevention.
  - Same recipient + same subject within 60 seconds → rejected.

CTO Change 5 applied: date-based log path.
  - storage/logs/YYYY/MM/DD.json

All limits are constants. AI cannot change them.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from ..models.communication import RateLimitState, SendLog, SendRecord

logger = logging.getLogger(__name__)

DAILY_LIMIT = 10
HOURLY_LIMIT = 2
DUPLICATE_WINDOW_SECONDS = 60

STATE_FILENAME = "rate_state.json"


class RateLimitExceeded(Exception):
    pass


class DuplicateSendError(Exception):
    pass


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _log_path(storage_dir: str, date: datetime) -> Path:
    """Returns storage/logs/YYYY/MM/DD.json — CTO C5."""
    return (
        Path(storage_dir)
        / "logs"
        / str(date.year)
        / f"{date.month:02d}"
        / f"{date.day:02d}.json"
    )


def _state_path(storage_dir: str) -> Path:
    return Path(storage_dir) / STATE_FILENAME


def _load_state(storage_dir: str) -> RateLimitState:
    path = _state_path(storage_dir)
    now = datetime.now(timezone.utc)

    if not path.exists():
        return RateLimitState(
            date=now.strftime("%Y-%m-%d"),
            hour=now.hour,
        )

    raw = json.loads(path.read_text())
    state = RateLimitState(**raw)

    today = now.strftime("%Y-%m-%d")

    if state.date != today:
        # New day — full reset
        return RateLimitState(date=today, hour=now.hour)

    if state.hour != now.hour:
        # New hour — reset hourly counter only
        state = state.model_copy(update={"hour": now.hour, "hourly_count": 0})

    return state


def _save_state(storage_dir: str, state: RateLimitState) -> None:
    path = _state_path(storage_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(state.model_dump_json(indent=2))


def _load_today_log(storage_dir: str) -> SendLog:
    now = datetime.now(timezone.utc)
    path = _log_path(storage_dir, now)

    if not path.exists():
        return SendLog(date=now.strftime("%Y-%m-%d"))

    return SendLog.model_validate_json(path.read_text())


def _save_log(storage_dir: str, log: SendLog) -> None:
    now = datetime.now(timezone.utc)
    path = _log_path(storage_dir, now)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(log.model_dump_json(indent=2))


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def check_and_increment(storage_dir: str) -> None:
    """
    Validate rate limits before sending. Increment counters on pass.

    Checks:
      1. Daily limit  (10/day)
      2. Hourly limit (2/hour)

    Raises:
        RateLimitExceeded: If either limit is reached.
    """
    state = _load_state(storage_dir)

    if state.daily_count >= DAILY_LIMIT:
        raise RateLimitExceeded(
            f"Daily send limit reached ({DAILY_LIMIT}/day). "
            "Limit resets at midnight UTC."
        )

    if state.hourly_count >= HOURLY_LIMIT:
        raise RateLimitExceeded(
            f"Hourly send limit reached ({HOURLY_LIMIT}/hour). "
            "Wait until next hour to send again."
        )

    state = state.model_copy(update={
        "daily_count": state.daily_count + 1,
        "hourly_count": state.hourly_count + 1,
    })
    _save_state(storage_dir, state)

    logger.info(
        f"Rate limit OK. Daily: {state.daily_count}/{DAILY_LIMIT} | "
        f"Hourly: {state.hourly_count}/{HOURLY_LIMIT}"
    )


def check_duplicate(storage_dir: str, to: str, subject: str) -> None:
    """
    Reject if same recipient + subject was sent within DUPLICATE_WINDOW_SECONDS.

    Args:
        storage_dir: Storage directory.
        to: Recipient email.
        subject: Email subject.

    Raises:
        DuplicateSendError: If a duplicate is detected.
    """
    log = _load_today_log(storage_dir)
    now = datetime.now(timezone.utc)

    for record in log.records:
        sent_at = record.sent_at
        if sent_at.tzinfo is None:
            sent_at = sent_at.replace(tzinfo=timezone.utc)

        seconds_ago = (now - sent_at).total_seconds()

        if (
            record.to.lower() == to.lower()
            and record.subject.lower() == subject.lower()
            and seconds_ago <= DUPLICATE_WINDOW_SECONDS
        ):
            raise DuplicateSendError(
                f"Duplicate send detected: same recipient and subject sent "
                f"{int(seconds_ago)}s ago. Wait {DUPLICATE_WINDOW_SECONDS}s between identical emails."
            )


def record_send(storage_dir: str, record: SendRecord) -> None:
    """
    Append a SendRecord to today's date-based log file.

    Args:
        storage_dir: Storage directory.
        record: Completed SendRecord from email_sender.send_email().
    """
    log = _load_today_log(storage_dir)
    log.records.append(record)
    _save_log(storage_dir, log)
    logger.info(f"Send recorded in log. Total today: {len(log.records)}")


def get_status(storage_dir: str) -> dict:
    """Return current rate limit state as a readable dict for CLI status command."""
    state = _load_state(storage_dir)
    return {
        "date": state.date,
        "hour": state.hour,
        "daily_sent": state.daily_count,
        "daily_remaining": max(0, DAILY_LIMIT - state.daily_count),
        "hourly_sent": state.hourly_count,
        "hourly_remaining": max(0, HOURLY_LIMIT - state.hourly_count),
    }
