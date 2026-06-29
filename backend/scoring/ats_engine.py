"""
CareerOS - ATS Score Engine
Sprint 2: Resume Intelligence

FULLY DETERMINISTIC — No AI used here per CTO constitution.
Regex > AI. Rule Engine > AI. This is exactly that.

Scoring weights:
  Skills      → 40
  Experience  → 20
  Education   → 10
  Projects    → 15
  Keywords    → 15
  Total       → 100
"""

from rapidfuzz import fuzz
from backend.models.resume import Resume
from backend.models.job_description import JobDescription
from backend.models.ats_result import ATSResult
from backend.utils.logger import get_logger

logger = get_logger(__name__)

WEIGHTS = {
    "skills":     40,
    "experience": 20,
    "education":  10,
    "projects":   15,
    "keywords":   15,
}

FUZZY_THRESHOLD = 80  # % similarity for fuzzy skill match

EDUCATION_TIERS = {
    "phd": 5, "m.tech": 4, "mtech": 4, "master": 4, "mba": 4,
    "b.tech": 3, "btech": 3, "b.e": 3, "be": 3, "bachelor": 3,
    "b.sc": 2, "bsc": 2, "diploma": 1,
}


class ATSEngine:

    def score(self, resume: Resume, jd: JobDescription) -> ATSResult:
        """
        Score resume against job description.
        Returns ATSResult with section scores and recommendations.
        """
        result = ATSResult(
            job_id=jd.job_id,
            company=jd.company,
            role=jd.title,
        )

        result.skills_score,     matched_sk, missing_sk = self._score_skills(resume, jd)
        result.experience_score                          = self._score_experience(resume, jd)
        result.education_score                           = self._score_education(resume, jd)
        result.projects_score,   matched_kw              = self._score_projects(resume, jd)
        result.keywords_score,   matched_kw2, missing_kw = self._score_keywords(resume, jd)

        result.matched_skills   = matched_sk
        result.missing_skills   = missing_sk
        result.matched_keywords = list(dict.fromkeys(matched_kw + matched_kw2))
        result.missing_keywords = missing_kw

        result.total_score = round(
            result.skills_score +
            result.experience_score +
            result.education_score +
            result.projects_score +
            result.keywords_score,
            2
        )
        result.total_score = max(0.0, min(100.0, result.total_score))

        result.recommendations = self._generate_recommendations(result, resume, jd)

        logger.info(
            f"ATS Score: {result.total_score}/100 | "
            f"{jd.title} @ {jd.company} | "
            f"Skills: {result.skills_score}/40"
        )
        return result

    def _score_skills(
        self, resume: Resume, jd: JobDescription
    ) -> tuple[float, list[str], list[str]]:
        """
        Skills match: fuzzy comparison of JD required skills vs resume skills.
        Returns (score, matched, missing).
        """
        if not jd.required_skills:
            return WEIGHTS["skills"] * 0.5, [], []

        resume_skills = [s.lower() for s in resume.skills]
        matched = []
        missing = []

        for req_skill in jd.required_skills:
            req_lower = req_skill.lower()
            # Exact match first
            if req_lower in resume_skills:
                matched.append(req_skill)
                continue
            # Fuzzy match
            best = max(
                (fuzz.ratio(req_lower, rs) for rs in resume_skills),
                default=0
            )
            if best >= FUZZY_THRESHOLD:
                matched.append(req_skill)
            else:
                missing.append(req_skill)

        ratio = len(matched) / len(jd.required_skills) if jd.required_skills else 0
        score = round(WEIGHTS["skills"] * ratio, 2)
        return score, matched, missing

    def _score_experience(self, resume: Resume, jd: JobDescription) -> float:
        """
        Experience match:
        - Internship/fresher role + any experience = full marks
        - Has experience entries = good score
        - No experience = partial
        """
        exp_req = (jd.experience_required or "").lower()
        has_experience = len(resume.experience) > 0

        # Internship or fresher role
        if any(w in exp_req for w in ["intern", "fresher", "0-1", "no experience"]):
            return float(WEIGHTS["experience"])

        # Has experience
        if has_experience:
            return float(WEIGHTS["experience"])

        # No experience but role needs it
        return WEIGHTS["experience"] * 0.3

    def _score_education(self, resume: Resume, jd: JobDescription) -> float:
        """
        Education match:
        - CS/IT degree for tech role = full marks
        - Any degree = partial marks
        """
        if not resume.education:
            return 0.0

        edu = resume.education[0]
        degree_lower = edu.degree.lower()

        # CS/IT related degree
        cs_keywords = [
            "computer science", "information technology", "software",
            "engineering", "b.tech", "btech", "cse", "it"
        ]
        if any(kw in degree_lower for kw in cs_keywords):
            return float(WEIGHTS["education"])

        # Any degree
        return WEIGHTS["education"] * 0.6

    def _score_projects(
        self, resume: Resume, jd: JobDescription
    ) -> tuple[float, list[str]]:
        """
        Projects match: check if project technologies overlap with JD skills.
        Returns (score, matched_keywords).
        """
        if not resume.projects or not jd.required_skills:
            return WEIGHTS["projects"] * 0.3, []

        jd_skills_lower = {s.lower() for s in jd.required_skills}
        matched_keywords = []

        project_tech_pool = set()
        for proj in resume.projects:
            for tech in proj.technologies:
                project_tech_pool.add(tech.lower())
            for bullet in proj.bullets:
                for skill in jd_skills_lower:
                    if skill in bullet.lower():
                        project_tech_pool.add(skill)

        for skill in jd_skills_lower:
            if skill in project_tech_pool:
                matched_keywords.append(skill)

        if not jd_skills_lower:
            return WEIGHTS["projects"] * 0.5, []

        ratio = len(matched_keywords) / len(jd_skills_lower)
        score = round(WEIGHTS["projects"] * min(ratio * 1.5, 1.0), 2)
        return score, matched_keywords

    def _score_keywords(
        self, resume: Resume, jd: JobDescription
    ) -> tuple[float, list[str], list[str]]:
        """
        Keyword coverage: check JD keywords in full resume text.
        Returns (score, matched, missing).
        """
        if not jd.keywords:
            return WEIGHTS["keywords"] * 0.5, [], []

        resume_text = resume.all_text()
        matched = []
        missing = []

        for kw in jd.keywords:
            if kw.lower() in resume_text:
                matched.append(kw)
            else:
                missing.append(kw)

        ratio = len(matched) / len(jd.keywords) if jd.keywords else 0
        score = round(WEIGHTS["keywords"] * ratio, 2)
        return score, matched, missing

    def _generate_recommendations(
        self, result: ATSResult, resume: Resume, jd: JobDescription
    ) -> list[str]:
        """Generate actionable improvement recommendations."""
        recs = []

        if result.missing_skills:
            top_missing = result.missing_skills[:3]
            recs.append(
                f"Add these skills if you have them: {', '.join(top_missing)}"
            )

        if result.skills_score < WEIGHTS["skills"] * 0.5:
            recs.append(
                "Skills match is below 50%. Consider applying to roles "
                "that better match your current skill set."
            )

        if result.missing_keywords:
            recs.append(
                f"Include these keywords in your resume: "
                f"{', '.join(result.missing_keywords[:3])}"
            )

        if result.projects_score < WEIGHTS["projects"] * 0.5:
            recs.append(
                "Highlight projects that use technologies mentioned in this JD."
            )

        if result.total_score >= 85:
            recs.append("Strong match — prioritize this application.")
        elif result.total_score >= 70:
            recs.append("Good match — tailor resume bullets to highlight relevant experience.")
        elif result.total_score < 50:
            recs.append("Low match — consider skipping or applying with a strong cover letter.")

        return recs
