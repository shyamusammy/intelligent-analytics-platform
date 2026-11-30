"""Serializable results for target-free clustering."""

from pydantic import BaseModel, Field

from app.schemas.feature_engineering import FeatureDecision


class ClusteringValidationResult(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class ClusterCandidate(BaseModel):
    cluster_count: int
    inertia: float
    silhouette_score: float | None = None


class ClusterSummary(BaseModel):
    cluster: int
    record_count: int
    share: float


class UnsupervisedResult(BaseModel):
    validation: ClusteringValidationResult
    algorithm: str = "kmeans"
    selected_cluster_count: int | None = None
    feature_count: int = 0
    candidates: list[ClusterCandidate] = Field(default_factory=list)
    clusters: list[ClusterSummary] = Field(default_factory=list)
    excluded_columns: list[FeatureDecision] = Field(default_factory=list)
