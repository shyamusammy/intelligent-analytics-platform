from pydantic import BaseModel

from app.schemas.analytics import AnalyticsEngineResult
from app.schemas.etl import ETLProfile
from app.schemas.ml import MLEngineResult
from app.schemas.cleaning import CleaningReport
from app.schemas.dashboard import DashboardResult
from app.schemas.feature_engineering import FeatureEngineeringReport
from app.schemas.unsupervised import UnsupervisedResult
from app.schemas.anomaly_detection import AnomalyDetectionResult
from app.schemas.explainability import ExplainabilityResult
from app.schemas.insight_candidates import InsightCandidateResult
from app.schemas.business_brief import BusinessBriefResult


class PlatformPipelineResult(BaseModel):
    etl: ETLProfile
    cleaning: CleaningReport | None = None
    analytics: AnalyticsEngineResult
    ml: MLEngineResult | None = None
    dashboard: DashboardResult | None = None
    feature_engineering: FeatureEngineeringReport | None = None
    unsupervised: UnsupervisedResult | None = None
    anomaly_detection: AnomalyDetectionResult | None = None
    explainability: ExplainabilityResult | None = None
    insight_candidates: InsightCandidateResult | None = None
    business_brief: BusinessBriefResult | None = None
    status: str = "success"
    warnings: list[str] = []


class DatasetPipelineRequest(BaseModel):
    """Identifies a dataset to process within a workspace."""

    workspace_id: str
    dataset_id: str


class PlatformRunRequest(DatasetPipelineRequest):
    """Request for a complete ETL, analytics, and ML run."""

    target_column: str | None = None
