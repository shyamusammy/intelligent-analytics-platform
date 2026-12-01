from app.schemas.anomaly_detection import AnomalyDetectionResult, AnomalyValidationResult
from app.schemas.context import KnowledgeContext
from types import SimpleNamespace

from app.core.enums import MLEstimator
from app.schemas.explainability import (
    ExplainabilityResult,
    ExplainabilityValidationResult,
    FeatureImportance,
    ModelExplanation,
)
from app.schemas.unsupervised import (
    ClusterCandidate,
    ClusteringValidationResult,
    UnsupervisedResult,
)
from app.services.insight_candidates import InsightCandidateEngine


def test_candidates_include_completed_target_free_stages():
    knowledge = KnowledgeContext(
        unsupervised_result=UnsupervisedResult(
            validation=ClusteringValidationResult(valid=True),
            selected_cluster_count=3,
            feature_count=4,
            candidates=[ClusterCandidate(cluster_count=3, inertia=1.0, silhouette_score=0.4)],
        ),
        anomaly_detection_result=AnomalyDetectionResult(
            validation=AnomalyValidationResult(valid=True),
            anomaly_count=2,
            anomaly_share=0.1,
        ),
    )

    result = InsightCandidateEngine().run(knowledge)

    assert result.validation.valid
    assert [candidate.source for candidate in result.candidates] == [
        "clustering",
        "anomaly_detection",
    ]
    assert result.candidates[1].priority == "attention"


def test_candidates_warn_when_no_stage_has_results():
    result = InsightCandidateEngine().run(KnowledgeContext())

    assert result.validation.valid
    assert not result.candidates
    assert result.validation.warnings


def test_weakly_separated_clusters_produce_no_candidate():
    knowledge = KnowledgeContext(
        unsupervised_result=UnsupervisedResult(
            validation=ClusteringValidationResult(valid=True),
            selected_cluster_count=4,
            candidates=[ClusterCandidate(cluster_count=4, inertia=1.0, silhouette_score=0.19)],
        ),
    )

    assert not InsightCandidateEngine().run(knowledge).candidates


def _explanation(estimator: str, feature: str) -> ModelExplanation:
    return ModelExplanation(
        estimator=estimator,
        method="native_feature_importance",
        available=True,
        top_features=[FeatureImportance(feature=feature, importance=0.5)],
    )


def test_model_driver_describes_the_selected_model():
    knowledge = KnowledgeContext(
        explainability_result=ExplainabilityResult(
            validation=ExplainabilityValidationResult(valid=True),
            models=[
                _explanation("linear_regression", "age"),
                _explanation("extra_trees_regressor", "engine"),
            ],
        ),
    )
    best = SimpleNamespace(trained_model=SimpleNamespace(estimator=MLEstimator.EXTRA_TREES_REGRESSOR))
    knowledge.ml_result = SimpleNamespace(evaluation_result=SimpleNamespace(best_model=best), task_type=None)

    drivers = [c for c in InsightCandidateEngine().run(knowledge).candidates if c.source == "explainability"]

    assert [driver.evidence["feature"] for driver in drivers] == ["engine"]
