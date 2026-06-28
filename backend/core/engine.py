"""
CareerOS - Core Engine
Sprint 1: Orchestrates connectors, ranker, and storage
"""

from typing import Optional
from backend.connectors.internshala import InternshalaConnector
from backend.connectors.remoteok import RemoteOKConnector
from backend.connectors.wellfound import WellfoundConnector
from backend.ranking.ranker import JobRanker
from backend.storage.json_store import JSONStore
from backend.config.config import Config
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class CareerEngine:

    def __init__(self, config: Config):
        self.config = config
        self.store = JSONStore()
        self.ranker = JobRanker(
            preferred_skills=config.filters.get("skills", []),
            preferred_location=config.filters.get("location", ""),
        )
        self._build_connectors()

    def _build_connectors(self):
        self.connectors = []
        sources = self.config.sources

        if sources.get("internshala", True):
            self.connectors.append(InternshalaConnector(
                timeout=self.config.request_timeout,
                user_agent=self.config.user_agent,
            ))

        if sources.get("remoteok", True):
            self.connectors.append(RemoteOKConnector(
                timeout=self.config.request_timeout,
                user_agent=self.config.user_agent,
            ))

        if sources.get("wellfound", True):
            self.connectors.append(WellfoundConnector(
                timeout=self.config.request_timeout,
                user_agent=self.config.user_agent,
            ))

        logger.info(f"Connectors loaded: {[c.__class__.__name__ for c in self.connectors]}")

    def fetch(
        self,
        skills: Optional[list[str]] = None,
        location: Optional[str] = None,
        remote_only: bool = False,
        source_filter: Optional[str] = None,
    ) -> dict:
        """Fetch jobs from all (or filtered) sources."""
        logger.info("=" * 50)
        logger.info("CareerOS — Fetch Started")

        skills = skills or self.config.filters.get("skills", [])
        location = location or self.config.filters.get("location", "")

        all_jobs = []

        for connector in self.connectors:
            name = connector.__class__.__name__.replace("Connector", "")

            # Filter by source if requested
            if source_filter and source_filter.lower() not in name.lower():
                continue

            logger.info(f"Fetching from {name}...")
            jobs = connector.get_jobs(skills=skills, location=location, remote_only=remote_only)
            all_jobs.extend(jobs)
            logger.info(f"{name}: {len(jobs)} jobs fetched")

        logger.info(f"Total raw jobs: {len(all_jobs)}")

        # Rank jobs
        ranked_jobs = self.ranker.rank_jobs(all_jobs)

        # Save to storage
        result = self.store.save_jobs(ranked_jobs)

        logger.info("Fetch complete.")
        logger.info("=" * 50)

        return {
            "fetched": len(all_jobs),
            "added": result["added"],
            "updated": result["updated"],
            "total_stored": result["total"],
        }

    def get_ranked_jobs(self, filters: dict = None, limit: int = 50) -> list:
        """Load and return ranked jobs from storage."""
        jobs = self.store.load_jobs(filters=filters)
        jobs = sorted(jobs, key=lambda j: j.score, reverse=True)
        return jobs[:limit]

    def get_status(self) -> dict:
        return self.store.get_status()

    def export(self, output_path: str) -> bool:
        from pathlib import Path
        return self.store.export_json(Path(output_path))
