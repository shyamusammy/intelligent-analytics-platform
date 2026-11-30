"""Serializable, model-level explainability results."""

from pydantic import BaseModel, Field


class ExplainabilityValidationResult(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class FeatureImportance(BaseModel):
    feature: str
    importance: float


class ModelExplanation(BaseModel):
    estimator: str
    method: str | None = None
    available: bool
    reason: str | None = None
    top_features: list[FeatureImportance] = Field(default_factory=list)


class ExplainabilityResult(BaseModel):
    validation: ExplainabilityValidationResult
    models: list[ModelExplanation] = Field(default_factory=list)
