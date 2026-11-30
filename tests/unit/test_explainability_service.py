import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression

from app.core.enums import MLEstimator
from app.schemas.ml import TrainResult, TrainedModel
from app.services.ml.factory import ModelFactory
from app.services.explainability import ModelExplainabilityService


def _trained_model(estimator, model):
    features = pd.DataFrame({"primary": [1, 2, 3, 4], "secondary": [0, 1, 0, 1]})
    target = pd.Series([1, 2, 3, 4])
    model.fit(features, target)
    return TrainedModel(
        estimator=estimator,
        model=model,
        predictions=model.predict(features),
        y_test=target,
        training_time=0.0,
    )


def test_explainability_ranks_linear_model_coefficients():
    result = ModelExplainabilityService().explain(
        TrainResult(models=[_trained_model(MLEstimator.LINEAR_REGRESSION, LinearRegression())])
    )

    explanation = result.models[0]
    assert result.validation.valid
    assert explanation.available
    assert explanation.method == "absolute_coefficient"
    assert explanation.top_features[0].feature == "primary"


def test_explainability_uses_native_tree_importance():
    result = ModelExplainabilityService().explain(
        TrainResult(
            models=[
                _trained_model(
                    MLEstimator.RANDOM_FOREST_REGRESSOR,
                    RandomForestRegressor(n_estimators=10, random_state=42),
                )
            ]
        )
    )

    explanation = result.models[0]
    assert explanation.available
    assert explanation.method == "native_feature_importance"
    assert explanation.top_features


def test_linear_importance_is_not_driven_by_feature_units():
    rng = np.random.default_rng(42)
    features = pd.DataFrame({"small": rng.uniform(0, 1, 200), "large": rng.uniform(0, 1000, 200)})
    # "large" moves the target ~10x more, but its raw coefficient is 100x smaller.
    target = features["small"] + 0.01 * features["large"] + rng.normal(0, 0.01, 200)
    model = ModelFactory.create(MLEstimator.LINEAR_REGRESSION).fit(features, target)
    trained = TrainedModel(
        estimator=MLEstimator.LINEAR_REGRESSION,
        model=model,
        predictions=model.predict(features),
        y_test=target,
        training_time=0.0,
    )

    explanation = ModelExplainabilityService().explain(TrainResult(models=[trained])).models[0]

    assert explanation.available
    assert explanation.top_features[0].feature == "large"
