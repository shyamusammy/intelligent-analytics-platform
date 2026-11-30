"""Serializable results for anomaly detection."""

from pydantic import BaseModel, Field

from app.schemas.feature_engineering import FeatureDecision


class AnomalyValidationResult(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AnomalyScoreSummary(BaseModel):
    minimum: float
    maximum: float
    mean: float


class AnomalyDetectionResult(BaseModel):
    validation: AnomalyValidationResult
    algorithm: str = "isolation_forest"
    feature_count: int = 0
    anomaly_count: int = 0
    anomaly_share: float = 0.0
    score_summary: AnomalyScoreSummary | None = None
    excluded_columns: list[FeatureDecision] = Field(default_factory=list)
