"""
CareerOS - RemoteOK Connector
Sprint 1: Opportunity Discovery Engine
RemoteOK provides a public JSON API — no scraping needed.
"""

from typing import Optional
from backend.connectors.base_connector import BaseConnector
from backend.models.job import Job
from backend.utils.logger import get_logger
from backend.utils.http import get_with_retry

logger = get_logger(__name__)

API_URL = "https://remoteok.com/api"


class RemoteOKConnector(BaseConnector):

    def connect(self) -> bool:
        try:
            resp = get_with_retry(API_URL, headers=self.headers, timeout=self.timeout)
            return resp is not None and resp.status_code == 200
        except Exception as e:
            logger.error(f"RemoteOK connect failed: {e}")
            return False

    def fetch_jobs(
        self,
        skills: Optional[list[str]] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
    ) -> list[dict]:
        try:
            resp = get_with_retry(API_URL, headers=self.headers, timeout=self.timeout)

            if resp is None or resp.status_code != 200:
                logger.warning(f"RemoteOK fetch failed")
                return []

            data = resp.json()
            # First item is metadata, skip it
            jobs = [j for j in data if isinstance(j, dict) and j.get("position")]

            # Filter by skills if provided
            if skills:
                skills_lower = [s.lower() for s in skills]
                filtered = []
                for job in jobs:
                    job_tags = [t.lower() for t in job.get("tags", [])]
                    job_text = (job.get("position", "") + " " + job.get("description", "")).lower()
                    if any(s in job_tags or s in job_text for s in skills_lower):
                        filtered.append(job)
                jobs = filtered

            logger.info(f"RemoteOK found {len(jobs)} jobs")
            return jobs[:50]  # Limit to 50

        except Exception as e:
            logger.error(f"RemoteOK fetch error: {e}")

        return []

    def normalize(self, raw_job: dict) -> Optional[Job]:
        try:
            title = raw_job.get("position", "")
            company = raw_job.get("company", "")
            url = raw_job.get("url", "") or f"https://remoteok.com/remote-jobs/{raw_job.get('id', '')}"

            if not title or not company:
                return None

            tags = raw_job.get("tags", [])
            skills = [t.strip() for t in tags if t.strip()]

            # Parse salary
            stipend = None
            salary_min = raw_job.get("salary_min")
            if salary_min:
                try:
                    stipend = float(salary_min) / 12  # Annual to monthly
                except Exception:
                    pass

            return Job(
                title=title,
                company=company,
                location="Remote",
                remote=True,
                skills=skills,
                stipend=stipend,
                source="RemoteOK",
                url=url,
                posted_date=raw_job.get("date"),
            )
        except Exception as e:
            logger.warning(f"RemoteOK normalize error: {e}")
            return None
