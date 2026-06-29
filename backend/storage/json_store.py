"""
CareerOS - JSON Storage Engine
Sprint 1.1: Local JSON persistence with duplicate prevention + validation
"""

import json
from pathlib import Path
from datetime import datetime
from backend.models.job import Job
from backend.utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_PATH = Path(__file__).parent.parent.parent / "data" / "jobs.json"


class JSONStore:

    def __init__(self, path: Path = DEFAULT_PATH):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file()

    def _ensure_file(self):
        if not self.path.exists():
            self._write({"jobs": [], "meta": {"last_updated": None, "total": 0}})
            logger.info(f"Created jobs.json at {self.path}")

    def _read(self) -> dict:
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if not self._validate_store_structure(data):
                    raise ValueError("Invalid structure")
                return data
        except (json.JSONDecodeError, ValueError) as e:
            logger.error(f"jobs.json corrupted or invalid ({e}). Resetting.")
            fresh = {"jobs": [], "meta": {"last_updated": None, "total": 0}}
            self._write(fresh)
            return fresh
        except Exception as e:
            logger.error(f"Read error: {e}")
            return {"jobs": [], "meta": {"last_updated": None, "total": 0}}

    def _write(self, data: dict):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Write error: {e}")

    def _validate_store_structure(self, data: dict) -> bool:
        """Validate top-level JSON structure."""
        if not isinstance(data, dict):
            return False
        if "jobs" not in data or not isinstance(data["jobs"], list):
            return False
        if "meta" not in data or not isinstance(data["meta"], dict):
            return False
        return True

    def _validate_job_dict(self, job_dict: dict) -> bool:
        """
        Validate a job dict before saving.
        Required fields must be non-empty strings.
        Returns True if valid, False if should be skipped.
        """
        required = ["title", "company", "location", "source", "url"]
        for field in required:
            value = job_dict.get(field)
            if not value or not isinstance(value, str) or not value.strip():
                logger.warning(
                    f"Skipping job — missing/empty '{field}': "
                    f"{job_dict.get('title', 'unknown')} @ {job_dict.get('company', 'unknown')}"
                )
                return False

        # URL must start with http
        url = job_dict.get("url", "")
        if not url.startswith("http"):
            logger.warning(f"Skipping job — invalid URL: '{url}'")
            return False

        # Score must be numeric 0-100
        score = job_dict.get("score", 0)
        if not isinstance(score, (int, float)) or not (0 <= score <= 100):
            logger.warning(f"Skipping job — invalid score: {score}")
            return False

        return True

    def save_jobs(self, jobs: list[Job]) -> dict:
        """
        Save jobs with duplicate prevention + per-record validation.
        Duplicate key: company + title + location
        If duplicate: update existing record.
        Invalid records: logged and skipped.
        Returns: {"added": N, "updated": N, "skipped": N, "total": N}
        """
        data = self._read()
        existing = {j["unique_key"]: j for j in data["jobs"] if "unique_key" in j}

        added = updated = skipped = 0

        for job in jobs:
            try:
                key = job.unique_key()
                job_dict = job.to_dict()
                job_dict["unique_key"] = key

                if not self._validate_job_dict(job_dict):
                    skipped += 1
                    continue

                if key in existing:
                    existing[key] = job_dict
                    updated += 1
                else:
                    existing[key] = job_dict
                    added += 1

            except Exception as e:
                logger.warning(f"Skipping job due to unexpected error: {e}")
                skipped += 1
                continue

        data["jobs"] = list(existing.values())
        data["meta"]["last_updated"] = datetime.now().isoformat()
        data["meta"]["total"] = len(data["jobs"])

        self._write(data)
        logger.info(
            f"Storage: +{added} new, ~{updated} updated, "
            f"{skipped} skipped, total={len(data['jobs'])}"
        )

        return {
            "added": added,
            "updated": updated,
            "skipped": skipped,
            "total": len(data["jobs"])
        }

    def load_jobs(self, filters: dict = None) -> list[Job]:
        """Load jobs from JSON, optionally filtered."""
        data = self._read()
        jobs = []

        for j in data["jobs"]:
            try:
                j_copy = {k: v for k, v in j.items() if k != "unique_key"}
                job = Job(**j_copy)

                if filters:
                    if filters.get("remote") and not job.remote:
                        continue
                    if filters.get("location") and filters["location"].lower() not in job.location.lower():
                        continue
                    if filters.get("skill"):
                        skill = filters["skill"].lower()
                        if not any(skill in s for s in job.skills):
                            continue
                    if filters.get("min_stipend") and job.stipend:
                        if job.stipend < filters["min_stipend"]:
                            continue

                jobs.append(job)
            except Exception as e:
                logger.warning(f"Skipping corrupted job record: {e}")
                continue

        return jobs

    def get_status(self) -> dict:
        data = self._read()
        return data.get("meta", {})

    def export_json(self, output_path: Path) -> bool:
        """Export all jobs to a separate JSON file."""
        try:
            data = self._read()
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            logger.info(f"Exported {data['meta'].get('total', 0)} jobs to {output_path}")
            return True
        except Exception as e:
            logger.error(f"Export error: {e}")
            return False
