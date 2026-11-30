"""Native global feature importance extraction for supported estimators."""

from __future__ import annotations

import numpy as np
from sklearn.pipeline import Pipeline

from app.core.constants import ExplainabilityConstants
from app.schemas.explainability import (
    ExplainabilityResult,
    ExplainabilityValidationResult,
    FeatureImportance,
    ModelExplanation,
)
from app.schemas.ml import TrainResult, TrainedModel


class ModelExplainabilityService:
    """Extract deterministic global importance without approximating unsupported models."""

    def explain(self, train_result: TrainResult) -> ExplainabilityResult:
        explanations = [self._explain_model(model) for model in train_result.models]
        available = any(explanation.available for explanation in explanations)
        warnings = []
        if not available:
            warnings.append("No trained model exposes native global feature importance.")
        return ExplainabilityResult(
            validation=ExplainabilityValidationResult(valid=True, warnings=warnings),
            models=explanations,
        )

    def _explain_model(self, trained_model: TrainedModel) -> ModelExplanation:
        model = trained_model.model
        estimator = trained_model.estimator.value
        feature_names = list(getattr(model, "feature_names_in_", []))
        if isinstance(model, Pipeline):
            model = model[-1]
        values: np.ndarray | None = None
        method: str | None = None

        if hasattr(model, "feature_importances_"):
            values = np.abs(np.asarray(model.feature_importances_, dtype=float))
            method = "native_feature_importance"
        elif hasattr(model, "coef_"):
            coefficients = np.asarray(model.coef_, dtype=float)
            values = np.abs(coefficients) if coefficients.ndim == 1 else np.mean(np.abs(coefficients), axis=0)
            method = "absolute_coefficient"

        if values is None:
            return ModelExplanation(
                estimator=estimator,
                available=False,
                reason="This estimator does not expose native global feature importance.",
            )
        if not feature_names or len(feature_names) != len(values):
            return ModelExplanation(
                estimator=estimator,
                available=False,
                reason="Feature names are unavailable or incompatible with model importance values.",
            )

        ranking = sorted(
            zip(feature_names, values, strict=True),
            key=lambda item: (-item[1], item[0]),
        )[: ExplainabilityConstants.TOP_FEATURES]
        return ModelExplanation(
            estimator=estimator,
            method=method,
            available=True,
            top_features=[
                FeatureImportance(feature=str(feature), importance=float(importance))
                for feature, importance in ranking
            ],
        )
