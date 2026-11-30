from sklearn.linear_model import LinearRegression
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.ensemble import HistGradientBoostingRegressor

from sklearn.preprocessing import StandardScaler

from app.core.enums import MLEstimator
from app.services.ml.factory import ModelFactory


def test_create_linear_regression():
    model = ModelFactory.create(
        MLEstimator.LINEAR_REGRESSION
    )

    assert isinstance(model[0], StandardScaler)
    assert isinstance(model[-1], LinearRegression)


def test_create_logistic_regression():
    model = ModelFactory.create(
        MLEstimator.LOGISTIC_REGRESSION
    )

    assert isinstance(model[0], StandardScaler)
    assert isinstance(model[-1], LogisticRegression)


def test_create_random_forest_regressor():
    model = ModelFactory.create(
        MLEstimator.RANDOM_FOREST_REGRESSOR
    )

    assert isinstance(
        model,
        RandomForestRegressor,
    )


def test_create_random_forest_classifier():
    model = ModelFactory.create(
        MLEstimator.RANDOM_FOREST_CLASSIFIER
    )

    assert isinstance(
        model,
        RandomForestClassifier,
    )


def test_create_advanced_regression_estimators():
    assert isinstance(
        ModelFactory.create(MLEstimator.EXTRA_TREES_REGRESSOR),
        ExtraTreesRegressor,
    )
    assert isinstance(
        ModelFactory.create(MLEstimator.HIST_GRADIENT_BOOSTING_REGRESSOR),
        HistGradientBoostingRegressor,
    )


def test_create_advanced_classification_estimators():
    assert isinstance(
        ModelFactory.create(MLEstimator.EXTRA_TREES_CLASSIFIER),
        ExtraTreesClassifier,
    )
    assert isinstance(
        ModelFactory.create(MLEstimator.HIST_GRADIENT_BOOSTING_CLASSIFIER),
        HistGradientBoostingClassifier,
    )


def test_random_forest_regressor_uses_random_state():
    model = ModelFactory.create(
        MLEstimator.RANDOM_FOREST_REGRESSOR
    )

    assert model.random_state == 42


def test_random_forest_classifier_uses_random_state():
    model = ModelFactory.create(
        MLEstimator.RANDOM_FOREST_CLASSIFIER
    )

    assert model.random_state == 42


def test_advanced_estimators_use_random_state():
    estimators = [
        MLEstimator.EXTRA_TREES_REGRESSOR,
        MLEstimator.EXTRA_TREES_CLASSIFIER,
        MLEstimator.HIST_GRADIENT_BOOSTING_REGRESSOR,
        MLEstimator.HIST_GRADIENT_BOOSTING_CLASSIFIER,
    ]

    assert all(ModelFactory.create(estimator).random_state == 42 for estimator in estimators)
