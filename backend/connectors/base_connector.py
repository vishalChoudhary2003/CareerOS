"""
CareerOS - Base Connector
Sprint 1: Source Abstraction Layer
"""

from abc import ABC, abstractmethod
from typing import Optional
from backend.models.job import Job
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class BaseConnector(ABC):
    """
    Abstract base class for all job source connectors.
    Every connector must implement these 4 methods.
    """

    def __init__(self, timeout: int = 20, user_agent: str = "CareerOS"):
        self.timeout = timeout
        self.user_agent = user_agent
        self.headers = {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

    @abstractmethod
    def connect(self) -> bool:
        """Test connection to the source. Returns True if reachable."""
        pass

    @abstractmethod
    def fetch_jobs(
        self,
        skills: Optional[list[str]] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
    ) -> list[dict]:
        """Fetch raw job data from source. Returns list of raw dicts."""
        pass

    @abstractmethod
    def normalize(self, raw_job: dict) -> Optional[Job]:
        """Convert raw job dict to Job model. Returns None if invalid."""
        pass

    def validate(self, job: Job) -> bool:
        """Validate a Job object. Returns True if valid."""
        try:
            if not job.title or not job.company or not job.url:
                return False
            return True
        except Exception as e:
            logger.warning(f"Validation failed: {e}")
            return False

    def get_jobs(
        self,
        skills: Optional[list[str]] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
    ) -> list[Job]:
        """
        Main method: fetch + normalize + validate.
        Called by the engine. Never crashes — logs errors and continues.
        """
        jobs = []

        try:
            if not self.connect():
                logger.warning(f"[{self.__class__.__name__}] Connection failed. Skipping.")
                return []

            raw_jobs = self.fetch_jobs(skills=skills, location=location, remote_only=remote_only)
            logger.info(f"[{self.__class__.__name__}] Fetched {len(raw_jobs)} raw listings")

            for raw in raw_jobs:
                try:
                    job = self.normalize(raw)
                    if job and self.validate(job):
                        jobs.append(job)
                except Exception as e:
                    logger.warning(f"[{self.__class__.__name__}] Normalize error: {e}")
                    continue

            logger.info(f"[{self.__class__.__name__}] Valid jobs: {len(jobs)}")

        except Exception as e:
            logger.error(f"[{self.__class__.__name__}] Fatal error: {e}")

        return jobs
