"""
CareerOS - Job Description Model
Sprint 2: Resume Intelligence
"""

from pydantic import BaseModel, Field
from typing import Optional


class JobDescription(BaseModel):
    job_id: str
    title: str
    company: str
    location: str
    remote: bool = False
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    experience_required: Optional[str] = None
    education_required: Optional[str] = None
    responsibilities: list[str] = Field(default_factory=list)
    source_url: str = ""
    raw_description: str = ""
