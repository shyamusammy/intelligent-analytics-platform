"""Deterministic, target-free K-Means clustering service."""

from __future__ import annotations

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from app.core.constants import UnsupervisedConstants
from app.repositories.dataset_repository import DatasetRepository
from app.schemas.context import KnowledgeContext
from app.schemas.unsupervised import (
    ClusterCandidate,
    ClusterSummary,
    ClusteringValidationResult,
    UnsupervisedResult,
)
from app.services.unsupervised.preprocessing import UnsupervisedFeaturePreparer


class UnsupervisedEngine:
    """Build and compare K-Means cluster candidates on cleaned datasets."""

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
    ) -> UnsupervisedResult:
        """Load a dataset and produce a compact, JSON-safe clustering result."""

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
    ) -> UnsupervisedResult:
        """Cluster an in-memory dataframe; primarily useful for pipeline tests."""

        features, excluded_columns, errors, warnings = self._preparer.prepare(
            dataframe,
            knowledge,
            target_column,
        )
        if errors:
            return UnsupervisedResult(
                validation=ClusteringValidationResult(
                    valid=False,
                    errors=errors,
                    warnings=warnings,
                ),
                feature_count=len(features.columns),
                excluded_columns=excluded_columns,
            )

        candidates: list[ClusterCandidate] = []
        fitted_models: list[tuple[ClusterCandidate, KMeans, pd.Series]] = []
        maximum_clusters = min(
            UnsupervisedConstants.MAX_CLUSTERS,
            len(features) - 1,
        )
        for cluster_count in range(UnsupervisedConstants.MIN_CLUSTERS, maximum_clusters + 1):
            model = KMeans(
                n_clusters=cluster_count,
                random_state=UnsupervisedConstants.RANDOM_STATE,
                n_init=UnsupervisedConstants.N_INIT,
            )
            labels = pd.Series(model.fit_predict(features), index=features.index)
            try:
                score = float(silhouette_score(features, labels))
            except ValueError:
                score = None
                warnings.append(
                    f"Could not calculate silhouette score for {cluster_count} clusters."
                )
            candidate = ClusterCandidate(
                cluster_count=cluster_count,
                inertia=float(model.inertia_),
                silhouette_score=score,
            )
            candidates.append(candidate)
            fitted_models.append((candidate, model, labels))

        if not fitted_models:
            return UnsupervisedResult(
                validation=ClusteringValidationResult(
                    valid=False,
                    errors=["No valid clustering candidates could be created."],
                    warnings=warnings,
                ),
                feature_count=len(features.columns),
                excluded_columns=excluded_columns,
            )

        selected, _, labels = max(
            fitted_models,
            key=lambda item: (
                item[0].silhouette_score is not None,
                item[0].silhouette_score if item[0].silhouette_score is not None else -float("inf"),
                -item[0].inertia,
            ),
        )
        counts = labels.value_counts().sort_index()
        clusters = [
            ClusterSummary(
                cluster=int(cluster),
                record_count=int(count),
                share=float(count / len(labels)),
            )
            for cluster, count in counts.items()
        ]
        return UnsupervisedResult(
            validation=ClusteringValidationResult(valid=True, warnings=warnings),
            selected_cluster_count=selected.cluster_count,
            feature_count=len(features.columns),
            candidates=candidates,
            clusters=clusters,
            excluded_columns=excluded_columns,
        )

