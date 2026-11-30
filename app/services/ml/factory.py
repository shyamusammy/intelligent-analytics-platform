from sklearn.base import BaseEstimator

from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from app.core.constants import MLConstants
from app.core.enums import MLEstimator


class ModelFactory:

    _MODEL_MAPPING = {
        MLEstimator.LINEAR_REGRESSION: LinearRegression,
        MLEstimator.LOGISTIC_REGRESSION: LogisticRegression,
        MLEstimator.RANDOM_FOREST_REGRESSOR: RandomForestRegressor,
        MLEstimator.RANDOM_FOREST_CLASSIFIER: RandomForestClassifier,
        MLEstimator.EXTRA_TREES_REGRESSOR: ExtraTreesRegressor,
        MLEstimator.EXTRA_TREES_CLASSIFIER: ExtraTreesClassifier,
        MLEstimator.HIST_GRADIENT_BOOSTING_REGRESSOR: HistGradientBoostingRegressor,
        MLEstimator.HIST_GRADIENT_BOOSTING_CLASSIFIER: HistGradientBoostingClassifier,
    }

    @staticmethod
    def create(
        estimator: MLEstimator
    ) -> BaseEstimator:

        model_class = ModelFactory._MODEL_MAPPING.get(
            estimator
        )

        if model_class is None:
            raise ValueError(
                f"Unsupported estimator: {estimator}"
            )

        if estimator in {
            MLEstimator.RANDOM_FOREST_REGRESSOR,
            MLEstimator.RANDOM_FOREST_CLASSIFIER,
            MLEstimator.EXTRA_TREES_REGRESSOR,
            MLEstimator.EXTRA_TREES_CLASSIFIER,
            MLEstimator.HIST_GRADIENT_BOOSTING_REGRESSOR,
            MLEstimator.HIST_GRADIENT_BOOSTING_CLASSIFIER,
        }:
            return model_class(
                random_state=MLConstants.RANDOM_STATE
            )

        # Scaled inputs make linear coefficients comparable across features.
        return make_pipeline(StandardScaler(), model_class())
