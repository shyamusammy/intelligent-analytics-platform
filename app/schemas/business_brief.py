"""AI-written business brief built only from verified pipeline findings."""

from pydantic import BaseModel, Field


class BriefFinding(BaseModel):
    headline: str
    explanation: str
    evidence_ids: list[int]


class BriefDraft(BaseModel):
    """The structured output the model must return."""

    executive_summary: list[str]
    key_findings: list[BriefFinding]
    recommended_actions: list[str]
    caveats: list[str]


class BriefEvidence(BaseModel):
    id: int
    title: str
    source: str


class BusinessBriefValidationResult(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class BusinessBriefResult(BaseModel):
    validation: BusinessBriefValidationResult
    available: bool = False
    reason: str | None = None
    model: str | None = None
    objective: str | None = None
    executive_summary: list[str] = Field(default_factory=list)
    key_findings: list[BriefFinding] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    caveats: list[str] = Field(default_factory=list)
    evidence: list[BriefEvidence] = Field(default_factory=list)
    dropped_statements: int = 0
