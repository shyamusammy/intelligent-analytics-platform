"""Structured, deterministic candidates for future intelligence layers."""

from typing import Any

from pydantic import BaseModel, Field


class InsightCandidateValidationResult(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class InsightCandidate(BaseModel):
    title: str
    description: str
    source: str
    priority: str = "info"
    evidence: dict[str, Any] = Field(default_factory=dict)


class InsightCandidateResult(BaseModel):
    validation: InsightCandidateValidationResult
    candidates: list[InsightCandidate] = Field(default_factory=list)
