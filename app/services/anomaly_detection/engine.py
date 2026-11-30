"""Deterministic Isolation Forest anomaly detection."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from app.core.constants import AnomalyDetectionConstants
from app.repositories.dataset_repository import DatasetRepository
from app.schemas.anomaly_detection import (
    AnomalyDetectionResult,
    AnomalyScoreSummary,
    AnomalyValidationResult,
)
from app.schemas.context import KnowledgeContext
from app.services.unsupervised.preprocessing import UnsupervisedFeaturePreparer


class AnomalyDetectionEngine:
    """Detect unusual observations without persisting row-level identifiers."""

    def __init__(self, dataset_repository: DatasetRepository | None = None) -> None:
        self._dataset_repository = dataset_repository or DatasetRepository()
        self._preparer = UnsupervisedFeaturePreparer()

    def run(
        self,
        workspace_id: str,
        dataset_id: str,
        knowledge: KnowledgeContext,
        target_column: str | None = None,
        use_cleaned_dataset: bool = True,
    ) -> AnomalyDetectionResult:
        dataframe = (
            self._dataset_repository.load_cleaned_dataframe(workspace_id, dataset_id)
            if use_cleaned_dataset
            else self._dataset_repository.load_dataframe(workspace_id, dataset_id)
        )
        return self.run_dataframe(dataframe, knowledge, target_column)

    def run_dataframe(
        self,
        dataframe: pd.DataFrame,
        knowledge: KnowledgeContext,
        target_column: str | None = None,
    ) -> AnomalyDetectionResult:
        """Detect anomalies from an in-memory dataframe."""

        features, excluded_columns, errors, warnings = self._preparer.prepare(
            dataframe,
            knowledge,
            target_column,
        )
        if errors:
            return AnomalyDetectionResult(
                validation=AnomalyValidationResult(
                    valid=False,
                    errors=errors,
                    warnings=warnings,
                ),
                feature_count=len(features.columns),
                excluded_columns=excluded_columns,
            )

        model = IsolationForest(
            n_estimators=AnomalyDetectionConstants.N_ESTIMATORS,
            random_state=AnomalyDetectionConstants.RANDOM_STATE,
        )
        scores = model.fit(features).decision_function(features)
        first_quartile, third_quartile = np.percentile(scores, [25, 75])
        fence = first_quartile - AnomalyDetectionConstants.SCORE_FENCE_IQR_MULTIPLIER * (
            third_quartile - first_quartile
        )
        anomaly_count = int((scores < fence).sum())
        return AnomalyDetectionResult(
            validation=AnomalyValidationResult(valid=True, warnings=warnings),
            feature_count=len(features.columns),
            anomaly_count=anomaly_count,
            anomaly_share=float(anomaly_count / len(features)),
            score_summary=AnomalyScoreSummary(
                minimum=float(scores.min()),
                maximum=float(scores.max()),
                mean=float(scores.mean()),
            ),
            excluded_columns=excluded_columns,
        )
