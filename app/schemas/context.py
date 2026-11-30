from pydantic import BaseModel

from app.schemas.etl import ETLProfile
from app.schemas.analytics import AnalyticsEngineResult
from app.schemas.ml import MLEngineResult
from app.schemas.feature_engineering import FeatureEngineeringReport
from app.schemas.unsupervised import UnsupervisedResult
from app.schemas.anomaly_detection import AnomalyDetectionResult
from app.schemas.explainability import ExplainabilityResult
from app.schemas.insight_candidates import InsightCandidateResult


class KnowledgeContext(BaseModel):
    """
    Shared knowledge generated throughout the platform pipeline.

    This object allows downstream engines and services to consume
    previously generated artifacts without expanding method signatures.
    """

    etl_profile: ETLProfile | None = None

    analytics_result: AnalyticsEngineResult | None = None

    ml_result: MLEngineResult | None = None

    feature_engineering: FeatureEngineeringReport | None = None

    unsupervised_result: UnsupervisedResult | None = None

    anomaly_detection_result: AnomalyDetectionResult | None = None

    explainability_result: ExplainabilityResult | None = None

    insight_candidate_result: InsightCandidateResult | None = None
