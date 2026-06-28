"""
CareerOS - Resume Tailor Agent
Sprint 2: Resume Intelligence

Uses Claude API to rewrite resume bullets and improve wording.

STRICT RULES (from CTO Constitution):
  ✅ Rewrite bullets for clarity and impact
  ✅ Reorder skills to match JD priority
  ✅ Highlight relevant projects
  ❌ NEVER invent projects
  ❌ NEVER invent experience
  ❌ NEVER invent skills
  ❌ NEVER invent education
  ❌ NEVER fabricate any information
"""

import json
import copy
import os
from anthropic import Anthropic
from backend.models.resume import Resume
from backend.models.job_description import JobDescription
from backend.models.ats_result import ATSResult
from backend.utils.logger import get_logger

logger = get_logger(__name__)

MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 4096


class ResumeTailor:

    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not found in .env file.\n"
                "Add: ANTHROPIC_API_KEY=your_key_here"
            )
        self.client = Anthropic(api_key=api_key)

    def tailor(
        self,
        resume: Resume,
        jd: JobDescription,
        ats_result: ATSResult,
    ) -> Resume:
        """
        Tailor resume for a specific job using Claude API.
        Returns a NEW Resume object — never modifies master resume.
        """
        logger.info(f"Tailoring resume for {jd.title} @ {jd.company}")

        tailored = copy.deepcopy(resume)

        # Step 1: Reorder skills to match JD priority
        tailored.skills = self._reorder_skills(resume.skills, jd)

        # Step 2: Rewrite bullets using Claude
        tailored = self._rewrite_bullets(tailored, jd, ats_result)

        # Step 3: Update summary for this role
        tailored.summary = self._tailor_summary(resume.summary or "", jd)

        logger.info(f"Resume tailored successfully for {jd.title} @ {jd.company}")
        return tailored

    def _reorder_skills(self, skills: list[str], jd: JobDescription) -> list[str]:
        """
        Reorder skills — JD-relevant skills first.
        Deterministic — no AI needed.
        """
        jd_skills_lower = {s.lower() for s in jd.required_skills}
        matched = [s for s in skills if s.lower() in jd_skills_lower]
        unmatched = [s for s in skills if s.lower() not in jd_skills_lower]
        return matched + unmatched

    def _rewrite_bullets(
        self, resume: Resume, jd: JobDescription, ats: ATSResult
    ) -> Resume:
        """
        Use Claude to rewrite resume bullets for impact.
        FACT-PRESERVATION is enforced via system prompt.
        """
        system_prompt = """You are a professional resume writer helping a student improve their resume.

STRICT RULES — You MUST follow these without exception:
1. NEVER invent, add, or fabricate any information
2. NEVER add skills, projects, experience, or education that is not already present
3. ONLY rewrite existing bullets to be more impactful and clear
4. Use strong action verbs (Built, Developed, Implemented, Designed, Achieved)
5. Add quantifiable metrics ONLY if they are already implied in the original text
6. Keep technical terms accurate — do not change technology names
7. Each rewritten bullet must convey the same factual content as the original

Return ONLY valid JSON. No explanation. No markdown. No preamble."""

        # Build bullet rewrite prompt
        bullets_to_rewrite = []
        for proj in resume.projects:
            for i, bullet in enumerate(proj.bullets):
                bullets_to_rewrite.append({
                    "id": f"proj_{proj.name}_{i}",
                    "original": bullet,
                    "context": f"Project: {proj.name} | Tech: {', '.join(proj.technologies)}"
                })

        for exp in resume.experience:
            for i, bullet in enumerate(exp.bullets):
                bullets_to_rewrite.append({
                    "id": f"exp_{exp.company}_{i}",
                    "original": bullet,
                    "context": f"Role: {exp.title} @ {exp.company}"
                })

        if not bullets_to_rewrite:
            return resume

        user_prompt = f"""Rewrite these resume bullets for a {jd.title} role at {jd.company}.

Job requires: {', '.join(jd.required_skills[:8])}
ATS matched skills: {', '.join(ats.matched_skills[:5])}

Bullets to rewrite:
{json.dumps(bullets_to_rewrite, indent=2)}

Return JSON array with same structure, replacing "original" with "rewritten":
[{{"id": "...", "original": "...", "rewritten": "..."}}]"""

        try:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=system_prompt,
                messages=[{"role": "user", "content": user_prompt}]
            )

            raw = response.content[0].text.strip()
            # Strip markdown fences if present
            raw = raw.replace("```json", "").replace("```", "").strip()
            rewritten_bullets = json.loads(raw)

            # Build lookup map
            bullet_map = {b["id"]: b["rewritten"] for b in rewritten_bullets}

            # Apply rewrites
            for proj in resume.projects:
                new_bullets = []
                for i, bullet in enumerate(proj.bullets):
                    key = f"proj_{proj.name}_{i}"
                    new_bullets.append(bullet_map.get(key, bullet))
                proj.bullets = new_bullets

            for exp in resume.experience:
                new_bullets = []
                for i, bullet in enumerate(exp.bullets):
                    key = f"exp_{exp.company}_{i}"
                    new_bullets.append(bullet_map.get(key, bullet))
                exp.bullets = new_bullets

            logger.info(f"Rewrote {len(rewritten_bullets)} bullets via Claude API")

        except json.JSONDecodeError as e:
            logger.warning(f"Claude returned invalid JSON — using original bullets: {e}")
        except Exception as e:
            logger.error(f"Claude API error — using original bullets: {e}")

        return resume

    def _tailor_summary(self, original_summary: str, jd: JobDescription) -> str:
        """
        Tailor the professional summary for this specific role.
        Uses Claude to rewrite — never adds false information.
        """
        if not original_summary:
            return original_summary

        system_prompt = """You are a resume writer. Rewrite the summary for a specific job.
RULES:
- Keep all factual information exactly as stated
- Do not add or invent any new information
- Adjust emphasis to match the job role
- Keep it under 3 sentences
- Return ONLY the rewritten summary text, nothing else"""

        try:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=200,
                system=system_prompt,
                messages=[{
                    "role": "user",
                    "content": (
                        f"Job: {jd.title} at {jd.company}\n"
                        f"Required skills: {', '.join(jd.required_skills[:5])}\n\n"
                        f"Original summary:\n{original_summary}"
                    )
                }]
            )
            tailored = response.content[0].text.strip()
            logger.info("Summary tailored via Claude API")
            return tailored
        except Exception as e:
            logger.warning(f"Summary tailor failed — using original: {e}")
            return original_summary
