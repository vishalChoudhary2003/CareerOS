"""
CareerOS - Job Ranking Engine v1
Sprint 1: Opportunity Discovery Engine

Scoring Weights (Total = 100):
- Skills Match   = 40
- Stipend        = 20
- Location Match = 20
- Remote Bonus   = 10
- Fresh Posting  = 10
"""

from typing import Optional
from datetime import datetime, timezone
from backend.models.job import Job
from backend.utils.logger import get_logger

logger = get_logger(__name__)

WEIGHTS = {
    "skills_match": 40,
    "stipend": 20,
    "location_match": 20,
    "remote_bonus": 10,
    "fresh_posting": 10,
}

STIPEND_BENCHMARK = 30000  # INR/month considered excellent


class JobRanker:

    def __init__(
        self,
        preferred_skills: Optional[list[str]] = None,
        preferred_location: Optional[str] = None,
    ):
        self.preferred_skills = [s.lower() for s in (preferred_skills or [])]
        self.preferred_location = (preferred_location or "").lower()

    def score(self, job: Job) -> float:
        """Calculate total score for a job. Returns 0.0 - 100.0"""
        total = 0.0

        total += self._score_skills(job)
        total += self._score_stipend(job)
        total += self._score_location(job)
        total += self._score_remote(job)
        total += self._score_freshness(job)

        # Clamp between 0 and 100
        return round(max(0.0, min(100.0, total)), 2)

    def _score_skills(self, job: Job) -> float:
        if not self.preferred_skills:
            return WEIGHTS["skills_match"] * 0.5  # Neutral if no preference

        job_skills = [s.lower() for s in job.skills]
        if not job_skills:
            return 0.0

        matches = sum(1 for s in self.preferred_skills if s in job_skills)
        ratio = matches / len(self.preferred_skills)
        return round(WEIGHTS["skills_match"] * ratio, 2)

    def _score_stipend(self, job: Job) -> float:
        if job.stipend is None:
            return WEIGHTS["stipend"] * 0.3  # Partial credit for unknown

        ratio = min(job.stipend / STIPEND_BENCHMARK, 1.0)
        return round(WEIGHTS["stipend"] * ratio, 2)

    def _score_location(self, job: Job) -> float:
        if not self.preferred_location:
            return WEIGHTS["location_match"] * 0.5  # Neutral

        if self.preferred_location in job.location.lower():
            return float(WEIGHTS["location_match"])

        return 0.0

    def _score_remote(self, job: Job) -> float:
        return float(WEIGHTS["remote_bonus"]) if job.remote else 0.0

    def _score_freshness(self, job: Job) -> float:
        if not job.posted_date:
            return WEIGHTS["fresh_posting"] * 0.5  # Neutral if unknown

        try:
            posted = datetime.fromisoformat(job.posted_date.replace("Z", "+00:00"))
            now = datetime.now(timezone.utc)
            days_old = (now - posted).days

            if days_old <= 1:
                return float(WEIGHTS["fresh_posting"])
            elif days_old <= 3:
                return WEIGHTS["fresh_posting"] * 0.8
            elif days_old <= 7:
                return WEIGHTS["fresh_posting"] * 0.5
            elif days_old <= 14:
                return WEIGHTS["fresh_posting"] * 0.2
            else:
                return 0.0
        except Exception:
            return WEIGHTS["fresh_posting"] * 0.5

    def rank_jobs(self, jobs: list[Job]) -> list[Job]:
        """Score and sort jobs by score descending."""
        for job in jobs:
            job.score = self.score(job)

        ranked = sorted(jobs, key=lambda j: j.score, reverse=True)
        logger.info(f"Ranked {len(ranked)} jobs")
        return ranked
