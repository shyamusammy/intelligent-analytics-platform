from app.schemas.anomaly_detection import AnomalyDetectionResult, AnomalyValidationResult
from app.schemas.context import KnowledgeContext
from app.schemas.unsupervised import ClusteringValidationResult, UnsupervisedResult
from app.services.insight_candidates import InsightCandidateEngine


def test_candidates_include_completed_target_free_stages():
    knowledge = KnowledgeContext(
        unsupervised_result=UnsupervisedResult(
            validation=ClusteringValidationResult(valid=True),
            selected_cluster_count=3,
            feature_count=4,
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
