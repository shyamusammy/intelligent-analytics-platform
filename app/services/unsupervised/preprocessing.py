"""Shared feature preparation for target-free learning stages."""

from __future__ import annotations

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.constants import UnsupervisedConstants
from app.schemas.context import KnowledgeContext
from app.schemas.etl import DetectedDataType
from app.schemas.feature_engineering import FeatureDecision
from app.services.feature_engineering.detector import FeatureDetector
from app.services.feature_engineering.generator import DatetimeFeatureGenerator


class UnsupervisedFeaturePreparer:
    """Prepare a scaled, target-free matrix for clustering and anomaly detection."""

    def __init__(self) -> None:
        self._detector = FeatureDetector()
        self._generator = DatetimeFeatureGenerator()

    def prepare(
        self,
        dataframe: pd.DataFrame,
        knowledge: KnowledgeContext,
        target_column: str | None,
    ) -> tuple[pd.DataFrame, list[FeatureDecision], list[str], list[str]]:
        errors: list[str] = []
        warnings: list[str] = []
        source = dataframe.drop(columns=[target_column], errors="ignore") if target_column else dataframe.copy()
        if len(source) < UnsupervisedConstants.MINIMUM_ROWS:
            errors.append(
                f"Target-free learning requires at least {UnsupervisedConstants.MINIMUM_ROWS} rows."
            )
            return pd.DataFrame(index=source.index), [], errors, warnings
        if source.empty or not len(source.columns):
            errors.append("No usable feature columns are available.")
            return pd.DataFrame(index=source.index), [], errors, warnings

        profile_datetimes = {
            column.name
            for column in (knowledge.etl_profile.schema_profile.columns if knowledge.etl_profile else [])
            if column.detected_type == DetectedDataType.DATETIME and column.name in source.columns
        }
        groups, excluded_columns = self._detector.detect(source, profile_datetimes)
        excluded_names = {item.column for item in excluded_columns}
        input_columns = [column for column in source.columns if column not in excluded_names]
        if not input_columns:
            errors.append("All feature columns were excluded as unsuitable.")
            return pd.DataFrame(index=source.index), excluded_columns, errors, warnings

        base, _ = self._generator.transform(source[input_columns], groups["datetime"])
        numeric = [column for column in base.columns if pd.api.types.is_numeric_dtype(base[column])]
        categorical = [column for column in base.columns if column not in numeric]
        if not numeric and not categorical:
            errors.append("No numeric or categorical features remain.")
            return pd.DataFrame(index=source.index), excluded_columns, errors, warnings

        transformer = ColumnTransformer(
            transformers=[
                (
                    "numeric",
                    Pipeline([
                        ("imputer", SimpleImputer(strategy="median")),
                        ("scaler", StandardScaler()),
                    ]),
                    numeric,
                ),
                (
                    "categorical",
                    Pipeline([
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
                    ]),
                    categorical,
                ),
            ],
            remainder="drop",
            verbose_feature_names_out=False,
        )
        values = transformer.fit_transform(base)
        return (
            pd.DataFrame(values, columns=list(transformer.get_feature_names_out()), index=base.index),
            excluded_columns,
            errors,
            warnings,
        )
