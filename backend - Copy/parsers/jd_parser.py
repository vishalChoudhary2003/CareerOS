"""
CareerOS - Job Description Parser
Sprint 2: Resume Intelligence

Reads job entries from Sprint 1 jobs.json and extracts
structured data using deterministic rules (no AI).
AI is NOT used here per CTO constitution.
"""

import json
import re
from pathlib import Path
from typing import Optional
from backend.models.job_description import JobDescription
from backend.utils.logger import get_logger

logger = get_logger(__name__)

JOBS_PATH = Path(__file__).parent.parent / "storage" / "jobs.json"

# Common tech keywords for extraction
TECH_KEYWORDS = {
    "python", "javascript", "typescript", "java", "c++", "c#", "go", "rust",
    "node.js", "nodejs", "react", "angular", "vue", "express", "django",
    "flask", "fastapi", "spring", "mysql", "postgresql", "mongodb", "redis",
    "docker", "kubernetes", "aws", "azure", "gcp", "git", "github", "linux",
    "html", "css", "rest", "graphql", "api", "sql", "nosql", "machine learning",
    "deep learning", "tensorflow", "pytorch", "pandas", "numpy", "scikit-learn",
    "data analysis", "data science", "nlp", "computer vision", "devops",
    "ci/cd", "agile", "scrum", "microservices", "jwt", "oauth", "firebase",
    "tailwind", "bootstrap", "next.js", "nextjs", "webpack", "vite",
}

EXPERIENCE_PATTERNS = [
    r"(\d+)\+?\s*years?\s*(?:of\s*)?experience",
    r"experience\s*(?:of\s*)?(\d+)\+?\s*years?",
    r"(\d+)\+?\s*yrs?\s*(?:of\s*)?experience",
    r"fresher|fresh graduate|0-1 years|no experience required",
]

EDUCATION_KEYWORDS = [
    "b.tech", "btech", "b.e", "be ", "bachelor", "b.sc", "bsc",
    "m.tech", "mtech", "master", "mba", "phd", "diploma",
    "computer science", "information technology", "engineering",
]


class JDParser:

    def __init__(self, jobs_path: Path = JOBS_PATH):
        self.jobs_path = jobs_path

    def load_all_jobs(self) -> list[dict]:
        """Load all jobs from jobs.json."""
        if not self.jobs_path.exists():
            raise FileNotFoundError(
                f"jobs.json not found at {self.jobs_path}\n"
                "Run 'python main.py fetch' first."
            )
        try:
            with open(self.jobs_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            jobs = data.get("jobs", [])
            logger.info(f"Loaded {len(jobs)} jobs from jobs.json")
            return jobs
        except json.JSONDecodeError as e:
            raise ValueError(f"jobs.json is corrupted: {e}")

    def parse_job(self, job_dict: dict) -> Optional[JobDescription]:
        """
        Parse a single job dict from jobs.json into JobDescription.
        Uses deterministic rules — no AI.
        """
        try:
            job_id = job_dict.get("unique_key", "") or (
                f"{job_dict.get('company','').lower()}|"
                f"{job_dict.get('title','').lower()}|"
                f"{job_dict.get('location','').lower()}"
            )

            title    = job_dict.get("title", "")
            company  = job_dict.get("company", "")
            location = job_dict.get("location", "")
            remote   = job_dict.get("remote", False)
            url      = job_dict.get("url", "")

            # Skills from Sprint 1 (already extracted)
            raw_skills = [s.lower() for s in job_dict.get("skills", [])]

            # Extract additional tech keywords from title
            title_keywords = self._extract_keywords(title)

            # Combine and deduplicate
            all_skills = list(dict.fromkeys(raw_skills + title_keywords))

            # Keywords = all tech terms found
            keywords = list(dict.fromkeys(all_skills + self._extract_keywords(title)))

            # Experience requirement from title heuristic
            experience_required = self._extract_experience(title + " " + " ".join(raw_skills))

            # Education requirement heuristic
            education_required = self._extract_education(title)

            # Build description from available data
            raw_desc = (
                f"{title} at {company}. "
                f"Location: {location}. "
                f"Skills required: {', '.join(raw_skills)}."
            )

            jd = JobDescription(
                job_id=job_id,
                title=title,
                company=company,
                location=location,
                remote=remote,
                required_skills=all_skills,
                preferred_skills=[],
                keywords=keywords,
                experience_required=experience_required,
                education_required=education_required,
                responsibilities=[],
                source_url=url,
                raw_description=raw_desc,
            )

            return jd

        except Exception as e:
            logger.warning(f"JD parse error for {job_dict.get('title','?')}: {e}")
            return None

    def parse_all(self) -> list[JobDescription]:
        """Parse all jobs from jobs.json."""
        raw_jobs = self.load_all_jobs()
        parsed = []
        for job in raw_jobs:
            jd = self.parse_job(job)
            if jd:
                parsed.append(jd)
        logger.info(f"Parsed {len(parsed)}/{len(raw_jobs)} job descriptions")
        return parsed

    def parse_by_index(self, index: int) -> Optional[JobDescription]:
        """Parse a specific job by index."""
        jobs = self.load_all_jobs()
        if index < 0 or index >= len(jobs):
            raise IndexError(f"Job index {index} out of range (total: {len(jobs)})")
        return self.parse_job(jobs[index])

    def _extract_keywords(self, text: str) -> list[str]:
        """Extract known tech keywords from text."""
        text_lower = text.lower()
        found = []
        for kw in TECH_KEYWORDS:
            if kw in text_lower:
                found.append(kw)
        return found

    def _extract_experience(self, text: str) -> Optional[str]:
        """Extract experience requirement from text."""
        text_lower = text.lower()
        if any(w in text_lower for w in ["fresher", "fresh graduate", "no experience", "0-1"]):
            return "Fresher / 0-1 years"
        if "intern" in text_lower:
            return "Internship / No experience required"
        for pattern in EXPERIENCE_PATTERNS[:2]:
            match = re.search(pattern, text_lower)
            if match:
                return f"{match.group(1)}+ years"
        return None

    def _extract_education(self, text: str) -> Optional[str]:
        """Extract education requirement from text."""
        text_lower = text.lower()
        for kw in EDUCATION_KEYWORDS:
            if kw in text_lower:
                return kw.upper()
        return None
