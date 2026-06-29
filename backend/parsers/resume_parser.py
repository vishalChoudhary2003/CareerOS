"""
CareerOS - Resume Parser
Sprint 2: Resume Intelligence

Reads master_resume.json and returns a validated Resume model.
Never modifies the master resume.
"""

import json
from pathlib import Path
from backend.models.resume import Resume
from backend.utils.logger import get_logger

logger = get_logger(__name__)

MASTER_RESUME_PATH = Path(__file__).parent.parent / "storage" / "master_resume.json"


class ResumeParser:

    def __init__(self, path: Path = MASTER_RESUME_PATH):
        self.path = path

    def parse(self) -> Resume:
        """
        Load and validate master_resume.json.
        Returns Resume model.
        Raises FileNotFoundError or ValueError on failure.
        """
        if not self.path.exists():
            raise FileNotFoundError(
                f"master_resume.json not found at {self.path}\n"
                "Please fill in your resume details in backend/storage/master_resume.json"
            )

        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"master_resume.json is not valid JSON: {e}")

        try:
            resume = Resume(**data)
            logger.info(
                f"Resume parsed: {resume.personal_info.name} | "
                f"{len(resume.skills)} skills | "
                f"{len(resume.projects)} projects | "
                f"{len(resume.experience)} experience"
            )
            return resume
        except Exception as e:
            raise ValueError(f"Resume validation failed: {e}")

    def parse_from_dict(self, data: dict) -> Resume:
        """Parse resume from a dict (for testing)."""
        try:
            return Resume(**data)
        except Exception as e:
            raise ValueError(f"Resume validation failed: {e}")
