"""
CareerOS - Resume Engine
Sprint 2: Orchestrates parse → ATS → tailor → PDF

Flow:
  jobs.json + master_resume.json
      → JD Parser + Resume Parser
      → ATS Engine
      → Resume Tailor (Claude API)
      → PDF Generator
      → metadata.json
"""

import os
from pathlib import Path
from backend.parsers.resume_parser import ResumeParser
from backend.parsers.jd_parser import JDParser
from backend.scoring.ats_engine import ATSEngine
from backend.generators.pdf_generator import PDFGenerator
from backend.utils.logger import get_logger

logger = get_logger(__name__)


class ResumeEngine:

    def __init__(self):
        self.resume_parser = ResumeParser()
        self.jd_parser     = JDParser()
        self.ats_engine    = ATSEngine()
        self.pdf_generator = PDFGenerator()

    def process_job(self, job_index: int, use_ai: bool = True) -> dict:
        """
        Full pipeline for one job:
        1. Parse master resume
        2. Parse JD from jobs.json
        3. ATS score
        4. Tailor resume (optional AI)
        5. Generate PDF

        Returns result dict with score, pdf_path, recommendations.
        """
        logger.info(f"Processing job index {job_index}")

        # Step 1: Parse resume
        resume = self.resume_parser.parse()

        # Step 2: Parse JD
        jd = self.jd_parser.parse_by_index(job_index)
        if not jd:
            raise ValueError(f"Could not parse job at index {job_index}")

        logger.info(f"Job: {jd.title} @ {jd.company}")

        # Step 3: ATS Score
        ats_result = self.ats_engine.score(resume, jd)
        logger.info(f"ATS Score: {ats_result.total_score}/100")

        # Step 4: Tailor resume (AI optional)
        tailored_resume = resume
        if use_ai and os.getenv("ANTHROPIC_API_KEY"):
            try:
                from backend.agents.resume_tailor import ResumeTailor
                tailor = ResumeTailor()
                tailored_resume = tailor.tailor(resume, jd, ats_result)
                logger.info("Resume tailored with Claude API")
            except Exception as e:
                logger.warning(f"AI tailoring failed, using original: {e}")
        else:
            logger.info("Skipping AI tailor (no API key or use_ai=False)")

        # Step 5: Generate PDF
        pdf_path = self.pdf_generator.generate(tailored_resume, ats_result)

        return {
            "job":             f"{jd.title} @ {jd.company}",
            "ats_score":       ats_result.total_score,
            "matched_skills":  ats_result.matched_skills,
            "missing_skills":  ats_result.missing_skills,
            "recommendations": ats_result.recommendations,
            "pdf_path":        str(pdf_path),
        }

    def score_only(self, job_index: int) -> dict:
        """ATS score only — no AI, no PDF."""
        resume    = self.resume_parser.parse()
        jd        = self.jd_parser.parse_by_index(job_index)
        ats_result = self.ats_engine.score(resume, jd)
        return {
            "job":             f"{jd.title} @ {jd.company}",
            "ats_score":       ats_result.total_score,
            "matched_skills":  ats_result.matched_skills,
            "missing_skills":  ats_result.missing_skills,
            "recommendations": ats_result.recommendations,
        }

    def process_top_jobs(self, limit: int = 5, min_score: float = 60.0) -> list[dict]:
        """
        Score all jobs, filter by min ATS score, process top N.
        Smart: only generates PDFs for good matches.
        """
        logger.info(f"Processing top {limit} jobs (min ATS: {min_score})")
        jobs = self.jd_parser.load_all_jobs()
        resume = self.resume_parser.parse()

        # Score all first
        scored = []
        for i, job_dict in enumerate(jobs):
            try:
                jd = self.jd_parser.parse_job(job_dict)
                if jd:
                    ats = self.ats_engine.score(resume, jd)
                    scored.append((i, ats.total_score, jd.title, jd.company))
            except Exception as e:
                logger.warning(f"Score failed for job {i}: {e}")

        # Filter and sort
        qualified = [s for s in scored if s[1] >= min_score]
        qualified.sort(key=lambda x: x[1], reverse=True)
        top = qualified[:limit]

        logger.info(f"Qualified jobs: {len(qualified)}, Processing top: {len(top)}")

        results = []
        for idx, score, title, company in top:
            try:
                result = self.process_job(idx)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to process {title} @ {company}: {e}")

        return results
