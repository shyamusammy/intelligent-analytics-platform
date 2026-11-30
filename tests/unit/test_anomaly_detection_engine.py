import numpy as np
import pandas as pd

from app.schemas.context import KnowledgeContext
from app.services.anomaly_detection import AnomalyDetectionEngine


def test_isolation_forest_returns_deterministic_compact_summary():
    dataframe = pd.DataFrame(
        {
            "amount": [10] * 19 + [500],
            "units": [2] * 19 + [100],
            "target": list(range(20)),
        }
    )
    engine = AnomalyDetectionEngine()

    first = engine.run_dataframe(dataframe, KnowledgeContext(), target_column="target")
    second = engine.run_dataframe(dataframe, KnowledgeContext(), target_column="target")

    assert first.validation.valid
    assert first.feature_count == 2
    assert first.anomaly_count == second.anomaly_count
    assert first.anomaly_share == second.anomaly_share
    assert first.score_summary is not None


def test_anomaly_detection_rejects_tiny_datasets():
    result = AnomalyDetectionEngine().run_dataframe(
        pd.DataFrame({"value": [1, 2, 3]}),
        KnowledgeContext(),
    )

    assert not result.validation.valid
    assert result.validation.errors


def _with_outliers(outlier_count: int) -> pd.DataFrame:
    rng = np.random.default_rng(7)
    normal = rng.normal(0, 1, size=(200, 2))
    outliers = rng.uniform(15, 40, size=(outlier_count, 2)) * rng.choice([-1, 1], size=(outlier_count, 2))
    return pd.DataFrame(np.vstack([normal, outliers]), columns=["a", "b"])


def test_anomaly_share_follows_the_data_not_a_fixed_rate():
    engine = AnomalyDetectionEngine()

    clean = engine.run_dataframe(_with_outliers(0), KnowledgeContext())
    few = engine.run_dataframe(_with_outliers(2), KnowledgeContext())
    many = engine.run_dataframe(_with_outliers(20), KnowledgeContext())

    assert clean.anomaly_share < 0.05
    assert few.anomaly_count >= 2
    assert many.anomaly_count >= 20
    assert many.anomaly_share > few.anomaly_share + 0.03
