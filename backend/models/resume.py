"""
CareerOS - Resume Model
Sprint 2: Resume Intelligence
"""

from pydantic import BaseModel, Field
from typing import Optional


class PersonalInfo(BaseModel):
    name: str
    email: str
    phone: str
    location: str
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None


class Education(BaseModel):
    degree: str
    institution: str
    location: str
    start_year: str
    end_year: str
    cgpa: Optional[str] = None
    relevant_courses: list[str] = Field(default_factory=list)


class Experience(BaseModel):
    title: str
    company: str
    location: str
    start_date: str
    end_date: str
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)


class Project(BaseModel):
    name: str
    description: str
    bullets: list[str] = Field(default_factory=list)
    technologies: list[str] = Field(default_factory=list)
    url: Optional[str] = None


class Certification(BaseModel):
    name: str
    issuer: str
    year: str
    url: Optional[str] = None


class Resume(BaseModel):
    personal_info: PersonalInfo
    summary: Optional[str] = None
    education: list[Education] = Field(default_factory=list)
    experience: list[Experience] = Field(default_factory=list)
    projects: list[Project] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    certifications: list[Certification] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)

    def all_text(self) -> str:
        """Return all resume text combined for keyword matching."""
        parts = [
            self.summary or "",
            " ".join(self.skills),
            " ".join(self.achievements),
        ]
        for exp in self.experience:
            parts.extend(exp.bullets)
            parts.extend(exp.technologies)
        for proj in self.projects:
            parts.append(proj.description)
            parts.extend(proj.bullets)
            parts.extend(proj.technologies)
        for edu in self.education:
            parts.append(edu.degree)
            parts.extend(edu.relevant_courses)
        return " ".join(parts).lower()
