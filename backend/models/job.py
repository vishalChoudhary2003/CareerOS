"""
CareerOS - Job Model
Sprint 1: Opportunity Discovery Engine
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


class Job(BaseModel):
    title: str
    company: str
    location: str
    remote: bool = False
    skills: list[str] = Field(default_factory=list)
    stipend: Optional[float] = None
    source: str
    url: str
    posted_date: Optional[str] = None
    score: float = 0.0
    fetched_at: str = Field(default_factory=lambda: datetime.now().isoformat())

    @field_validator("title", "company", "location", "source", "url")
    @classmethod
    def must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Field cannot be empty")
        return v.strip()

    @field_validator("skills", mode="before")
    @classmethod
    def normalize_skills(cls, v):
        if isinstance(v, list):
            return [s.strip().lower() for s in v if s.strip()]
        return []

    def unique_key(self) -> str:
        """Duplicate prevention key"""
        return f"{self.company.lower()}|{self.title.lower()}|{self.location.lower()}"

    def to_dict(self) -> dict:
        return self.model_dump()
