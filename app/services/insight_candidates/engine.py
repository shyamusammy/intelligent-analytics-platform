"""Combine completed analysis stages into factual insight candidates."""

from __future__ import annotations

import pandas as pd

from app.core.constants import InsightCandidateConstants, UnsupervisedConstants
from app.core.enums import InsightCategory
from app.schemas.context import KnowledgeContext
from app.schemas.insight_candidates import (
    InsightCandidate,
    InsightCandidateResult,
    InsightCandidateValidationResult,
)
from app.services.insight_candidates.target_drivers import target_driver_candidates


class InsightCandidateEngine:
    """Create concise, deterministic candidates without LLM-generated claims."""

    def run(
        self,
        knowledge: KnowledgeContext,
        dataframe: pd.DataFrame | None = None,
        target_column: str | None = None,
    ) -> InsightCandidateResult:
        # Most specific first: readers and the brief see what moves the target before general notes.
        candidates: list[InsightCandidate] = []
        if dataframe is not None and target_column:
            task_type = knowledge.ml_result.task_type.value if knowledge.ml_result and knowledge.ml_result.task_type else None
            candidates.extend(target_driver_candidates(dataframe, target_column, task_type))
        candidates.extend(self._model_candidates(knowledge))
        candidates.extend(self._explainability_candidates(knowledge))
        candidates.extend(self._clustering_candidates(knowledge))
        candidates.extend(self._anomaly_candidates(knowledge))
        candidates.extend(self._analytics_candidates(knowledge))

        warnings: list[str] = []
        if not candidates:
            warnings.append("No completed stage returned an insight candidate.")
        return InsightCandidateResult(
            validation=InsightCandidateValidationResult(valid=True, warnings=warnings),
            candidates=candidates[: InsightCandidateConstants.MAX_CANDIDATES],
        )

    def _analytics_candidates(self, knowledge: KnowledgeContext) -> list[InsightCandidate]:
        if not knowledge.analytics_result:
            return []
        return [
            InsightCandidate(
                title=insight.title,
                description=insight.description,
                source="analytics",
                priority=insight.severity.value,
                evidence={"category": insight.category.value},
            )
            for insight in knowledge.analytics_result.insights.insights
            # Row and column counts are already shown everywhere; they are not findings.
            if insight.category != InsightCategory.KPI
        ]

    def _model_candidates(self, knowledge: KnowledgeContext) -> list[InsightCandidate]:
        result = knowledge.ml_result
        if not result or not result.evaluation_result or not result.task_type:
            return []
        best = result.evaluation_result.best_model
        metrics = best.metrics.model_dump(mode="json")
        estimator = best.trained_model.estimator.value.replace("_", " ").title()
        if result.task_type.value == "regression" and "r2" in metrics:
            description = (
                f"The selected {estimator} reports R² of {metrics['r2']:.3f} "
                "on the held-out evaluation data."
            )
        elif result.task_type.value == "classification" and "accuracy" in metrics:
            description = (
                f"The selected {estimator} reports accuracy of {metrics['accuracy']:.3f} "
                "on the held-out evaluation data."
            )
        else:
            description = f"The selected model is {estimator}."
        return [
            InsightCandidate(
                title="Model Evaluation",
                description=description,
                source="machine_learning",
                evidence={"estimator": best.trained_model.estimator.value, **metrics},
            )
        ]

    def _explainability_candidates(self, knowledge: KnowledgeContext) -> list[InsightCandidate]:
        result = knowledge.explainability_result
        ml_result = knowledge.ml_result
        if not result or not ml_result or not ml_result.evaluation_result:
            return []
        # Describe the selected model only; other candidates can rank features differently.
        best_estimator = ml_result.evaluation_result.best_model.trained_model.estimator.value
        for explanation in result.models:
            if (
                explanation.estimator == best_estimator
                and explanation.available
                and explanation.top_features
            ):
                top_feature = explanation.top_features[0]
                return [
                    InsightCandidate(
                        title="Model Driver",
                        description=(
                            f"{top_feature.feature} has the highest reported global importance "
                            f"for {explanation.estimator.replace('_', ' ')}."
                        ),
                        source="explainability",
                        evidence={
                            "estimator": explanation.estimator,
                            "method": explanation.method,
                            "feature": top_feature.feature,
                            "importance": top_feature.importance,
                        },
                    )
                ]
        return []

    def _clustering_candidates(self, knowledge: KnowledgeContext) -> list[InsightCandidate]:
        result = knowledge.unsupervised_result
        if not result or not result.validation.valid or not result.selected_cluster_count:
            return []
        silhouette = next(
            (
                candidate.silhouette_score
                for candidate in result.candidates
                if candidate.cluster_count == result.selected_cluster_count
            ),
            None,
        )
        if silhouette is None or silhouette < UnsupervisedConstants.MIN_SILHOUETTE_FOR_INSIGHT:
            return []
        return [
            InsightCandidate(
                title="Dataset Segments",
                description=(
                    f"K-Means found {result.selected_cluster_count} reasonably separated "
                    f"segments (silhouette {silhouette:.2f}) in the prepared feature set."
                ),
                source="clustering",
                evidence={
                    "clusters": result.selected_cluster_count,
                    "silhouette_score": silhouette,
                    "feature_count": result.feature_count,
                },
            )
        ]

    def _anomaly_candidates(self, knowledge: KnowledgeContext) -> list[InsightCandidate]:
        result = knowledge.anomaly_detection_result
        if not result or not result.validation.valid or not result.anomaly_count:
            return []
        return [
            InsightCandidate(
                title="Potentially Unusual Records",
                description=(
                    f"Isolation Forest flagged {result.anomaly_count} record(s) "
                    f"({result.anomaly_share:.1%}) as potentially unusual."
                ),
                source="anomaly_detection",
                priority="attention",
                evidence={
                    "anomaly_count": result.anomaly_count,
                    "anomaly_share": result.anomaly_share,
                },
            )
        ]
