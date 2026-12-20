from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class Budget(BaseModel):
    currency: str = "USD"
    estimated_total: float = 0
    items: list[dict[str, Any]] = Field(default_factory=list)


class ProjectBlueprint(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    problem: str
    solution: str
    stem_categories: list[str] = Field(min_length=1)
    difficulty: str = Field(pattern="^(Beginner|Intermediate|Advanced)$")
    estimated_duration: str = ""
    materials: list[str] = Field(default_factory=list)
    methodology: list[str] = Field(default_factory=list)
    experiments: list[str] = Field(default_factory=list)
    timeline: list[str] = Field(default_factory=list)
    estimated_budget: Budget = Field(default_factory=Budget)
    expected_outcomes: list[str] = Field(default_factory=list)
    feasibility_notes: list[str] = Field(default_factory=list)
    safety_notes: list[str] = Field(default_factory=list)
    # Circuit diagram (ASCII/Mermaid text) or system architecture description.
    diagram: str = ""
    construction_steps: list[str] = Field(default_factory=list)


class GenerateIn(BaseModel):
    idea: str = Field(min_length=3, max_length=4000, description="Transcript or typed idea")


class GenerateOut(BaseModel):
    blueprint: ProjectBlueprint
    provider_note: str = ""


class ProjectCreate(BaseModel):
    original_idea: str = Field(min_length=3, max_length=4000)
    blueprint: ProjectBlueprint


class ProjectUpdate(BaseModel):
    blueprint: ProjectBlueprint | None = None
    status: str | None = Field(default=None, pattern="^(planning|building|testing|done)$")
    milestones: list[dict[str, Any]] | None = None
    observations: list[dict[str, Any]] | None = None


class ProjectOut(BaseModel):
    id: str
    original_idea: str
    blueprint: ProjectBlueprint
    status: str
    milestones: list[dict[str, Any]]
    observations: list[dict[str, Any]]
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MentorIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    project_id: str | None = None
    knowledge_level: str = Field(default="high_school", max_length=40)


class MentorOut(BaseModel):
    reply: str
