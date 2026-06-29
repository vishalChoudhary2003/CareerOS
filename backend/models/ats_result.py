"""
CareerOS - ATS Result Model
Sprint 2: Resume Intelligence
"""

from pydantic import BaseModel, Field


class ATSResult(BaseModel):
    job_id: str
    company: str
    role: str
    total_score: float = 0.0

    # Section scores
    skills_score: float = 0.0
    experience_score: float = 0.0
    education_score: float = 0.0
    projects_score: float = 0.0
    keywords_score: float = 0.0

    # Detail
    matched_skills: list[str] = Field(default_factory=list)
    missing_skills: list[str] = Field(default_factory=list)
    matched_keywords: list[str] = Field(default_factory=list)
    missing_keywords: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)

    def summary(self) -> str:
        grade = (
            "Excellent" if self.total_score >= 85 else
            "Good"      if self.total_score >= 70 else
            "Fair"      if self.total_score >= 50 else
            "Poor"
        )
        return (
            f"ATS Score: {self.total_score:.1f}/100 ({grade})\n"
            f"  Skills:     {self.skills_score:.1f}/40\n"
            f"  Experience: {self.experience_score:.1f}/20\n"
            f"  Education:  {self.education_score:.1f}/10\n"
            f"  Projects:   {self.projects_score:.1f}/15\n"
            f"  Keywords:   {self.keywords_score:.1f}/15\n"
            f"  Matched skills:  {self.matched_skills}\n"
            f"  Missing skills:  {self.missing_skills}\n"
        )
