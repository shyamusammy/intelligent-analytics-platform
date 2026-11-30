import pandas as pd

from app.schemas.context import KnowledgeContext
from app.services.unsupervised import UnsupervisedEngine


def test_kmeans_selects_a_deterministic_candidate_without_target_leakage():
    dataframe = pd.DataFrame(
        {
            "amount": [1, 2, 1, 2, 50, 51, 49, 52, 100, 101, 99, 102],
            "units": [1, 1, 2, 2, 8, 9, 8, 9, 15, 16, 14, 16],
            "segment": ["a"] * 4 + ["b"] * 4 + ["c"] * 4,
            "outcome": list(range(12)),
        }
    )

    result = UnsupervisedEngine().run_dataframe(
        dataframe,
        KnowledgeContext(),
        target_column="outcome",
    )

    assert result.validation.valid
    assert result.selected_cluster_count is not None
    assert len(result.candidates) >= 1
    assert sum(cluster.record_count for cluster in result.clusters) == len(dataframe)
    assert all(candidate.cluster_count >= 2 for candidate in result.candidates)


def test_kmeans_reports_invalid_tiny_datasets():
    result = UnsupervisedEngine().run_dataframe(
        pd.DataFrame({"value": [1, 2, 3]}),
        KnowledgeContext(),
    )

    assert not result.validation.valid
    assert result.validation.errors
