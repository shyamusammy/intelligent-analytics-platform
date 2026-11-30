"""Machine learning results view."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from components.layout import render_page_header, render_section_header
from components.metrics import metric_grid


def _as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _format_estimator_name(value: Any) -> str:
    """Convert a backend estimator identifier into a readable label."""

    if not value:
        return "—"
    return str(value).replace("_", " ").replace("-", " ").title()


def _format_number(value: Any, decimals: int = 2) -> str:
    try:
        return f"{float(value):,.{decimals}f}"
    except (TypeError, ValueError):
        return "—"


def _format_time(value: Any) -> str:
    try:
        return f"{float(value):.2f} s"
    except (TypeError, ValueError):
        return "—"


def _metric_value(name: str, value: Any) -> str:
    if name.lower() in {"r2", "accuracy", "precision", "recall", "f1_score"}:
        return _format_number(value, 3)
    return _format_number(value, 2)


def _comparison_rows(evaluations: list[Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for evaluation in evaluations:
        item = _as_dict(evaluation)
        metrics = _as_dict(item.get("metrics"))
        row: dict[str, Any] = {
            "Model": _format_estimator_name(item.get("estimator")),
        }
        for name, value in metrics.items():
            row[name.replace("_", " ").upper()] = _metric_value(name, value)
        row["Training Time"] = _format_time(item.get("training_time"))
        rows.append(row)
    return rows


def _render_validation(validation: dict[str, Any]) -> None:
    render_section_header("Model Validation")
    if validation.get("valid") is True:
        st.success("Model pipeline validated successfully.")
    else:
        st.error("Model validation failed.")
        errors = _as_list(validation.get("errors"))
        if errors:
            for error in errors:
                st.error(str(error))
        else:
            st.caption("No validation details were returned.")

    warnings = _as_list(validation.get("warnings"))
    for warning in warnings:
        st.warning(str(warning))


def _render_best_model(best_model: dict[str, Any]) -> None:
    render_section_header("Best Model", "Selected by the backend evaluation process.")
    if not best_model:
        st.info("No best model is available for this analysis.")
        return

    metrics = _as_dict(best_model.get("metrics"))
    st.subheader(_format_estimator_name(best_model.get("estimator")))
    hidden_metric_keys = {"mse", "mean_squared_error"}
    prominent_metrics = {
        name: value
        for name, value in metrics.items()
        if str(name).strip().lower() not in hidden_metric_keys
    }

    if prominent_metrics:
        metric_grid(
            [
                {
                    "label": name.replace("_", " ").upper(),
                    "value": _metric_value(name, value),
                    "accent": "success",
                }
                for name, value in prominent_metrics.items()
            ],
            columns=min(4, max(1, len(prominent_metrics))),
        )
    else:
        st.caption("No evaluation metrics were returned for the selected model.")


def _render_interpretation(task_type: str) -> None:
    render_section_header("Model Interpretation")
    if task_type == "regression":
        st.info(
            "MAE is the average absolute prediction error in the target's units. "
            "RMSE gives larger errors more weight. R² indicates the proportion "
            "of target variation explained on the evaluation data."
        )
    elif task_type == "classification":
        st.info(
            "Classification metrics describe how predictions compare with the "
            "held-out evaluation data. The displayed metrics are returned by the backend."
        )
    else:
        st.info("Metric definitions depend on the task type reported by the backend.")


def _render_explainability(ml: dict[str, Any]) -> None:
    """Render backend-provided global importance for the selected model."""

    explainability = _as_dict(ml.get("explainability"))
    if not explainability:
        return

    render_section_header(
        "Top Model Drivers",
        "Global feature importance describes model influence, not causation.",
    )
    best_estimator = _as_dict(ml.get("best_model")).get("estimator")
    explanations = [
        _as_dict(item)
        for item in _as_list(explainability.get("models"))
        if _as_dict(item)
    ]
    selected = next(
        (item for item in explanations if item.get("estimator") == best_estimator),
        explanations[0] if explanations else {},
    )
    if not selected:
        st.info("Model driver information is not available for this analysis.")
        return
    if not selected.get("available"):
        st.info(str(selected.get("reason") or "This model does not provide native feature importance."))
        return

    top_features = _as_list(selected.get("top_features"))
    rows = [
        {
            "Feature": item.get("feature") or "—",
            "Importance": _format_number(item.get("importance"), 4),
        }
        for item in (_as_dict(feature) for feature in top_features)
        if item
    ]
    if rows:
        st.caption(
            f"Method: {str(selected.get('method') or 'native importance').replace('_', ' ')}."
        )
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No ranked feature importances were returned for this model.")


def _decision_rows(decisions: list[Any]) -> list[dict[str, Any]]:
    """Convert serializable feature decisions into display rows."""

    rows: list[dict[str, Any]] = []
    for decision in decisions:
        item = _as_dict(decision)
        if not item:
            continue
        rows.append(
            {
                "Column": item.get("column") or "—",
                "Type": str(item.get("feature_type") or "—").replace("_", " ").title(),
                "Decision": str(item.get("decision") or "—").replace("_", " ").title(),
                "Reason": str(item.get("reason") or "—").replace("_", " ").title(),
                "Cardinality": item.get("cardinality") if item.get("cardinality") is not None else "—",
            }
        )
    return rows


def _render_feature_engineering(ml: dict[str, Any], result: dict[str, Any]) -> None:
    """Render compact, optional feature-engineering metadata from the API."""

    feature_engineering = _as_dict(ml.get("feature_engineering"))
    if not feature_engineering:
        feature_engineering = _as_dict(result.get("feature_engineering"))
    if not feature_engineering:
        return

    render_section_header(
        "Feature Engineering",
        "Features were prepared using training data only before model evaluation.",
    )
    metric_grid(
        [
            {
                "label": "Input Features",
                "value": _format_number(feature_engineering.get("original_feature_count"), 0),
                "accent": "primary",
            },
            {
                "label": "Generated Features",
                "value": _format_number(feature_engineering.get("generated_feature_count"), 0),
                "accent": "primary",
            },
            {
                "label": "Final Features",
                "value": _format_number(feature_engineering.get("final_feature_count"), 0),
                "accent": "success",
            },
            {
                "label": "Target Protected",
                "value": "Yes" if feature_engineering.get("target_column") else "—",
                "accent": "success",
            },
        ],
        columns=4,
    )

    validation = _as_dict(feature_engineering.get("validation"))
    if validation.get("valid") is False:
        st.error("Feature engineering validation failed.")
        for error in _as_list(validation.get("errors")):
            st.error(str(error))
    for warning in _as_list(validation.get("warnings")):
        st.warning(str(warning))

    decisions = _as_list(feature_engineering.get("decisions"))
    removed_columns = _as_list(feature_engineering.get("removed_columns"))
    rows = _decision_rows(decisions + removed_columns)
    if rows:
        with st.expander("View Feature Engineering Details"):
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def render(result: dict[str, Any]) -> None:
    """Render ML outputs defensively from the platform response."""

    render_page_header(
        "Machine Learning",
        "Evaluate predictive models and understand their performance.",
    )

    ml = _as_dict(_as_dict(result).get("ml"))
    if not ml:
        st.info("Machine learning results are not available for this analysis.")
        return

    task_type = str(ml.get("task_type") or "Not available")
    models_trained = ml.get("models_trained", 0)
    training_rows = ml.get("training_rows", 0)
    testing_rows = ml.get("testing_rows", 0)

    render_section_header("ML Overview")
    metric_grid(
        [
            {"label": "Task Type", "value": task_type.replace("_", " ").title(), "accent": "primary"},
            {"label": "Models Trained", "value": models_trained or "—", "accent": "primary"},
            {"label": "Training Rows", "value": _format_number(training_rows, 0), "accent": "primary"},
            {"label": "Testing Rows", "value": _format_number(testing_rows, 0), "accent": "primary"},
        ],
        columns=4,
    )

    _render_feature_engineering(ml, _as_dict(result))
    _render_validation(_as_dict(ml.get("validation")))

    evaluations = _as_list(ml.get("evaluations"))
    render_section_header("Model Comparison")
    rows = _comparison_rows(evaluations)
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No model evaluations are available for this analysis.")

    _render_best_model(_as_dict(ml.get("best_model")))
    _render_explainability(ml)
    _render_interpretation(task_type.lower())

    render_section_header("Training / Evaluation Summary")
    st.caption(
        f"Models were trained using {_format_number(training_rows, 0)} rows and "
        f"evaluated on {_format_number(testing_rows, 0)} rows. "
        f"{models_trained or 0} candidate model(s) were evaluated for a {task_type} task."
    )

    warnings = _as_list(ml.get("warnings"))
    if warnings:
        render_section_header("Warnings")
        for warning in warnings:
            st.warning(str(warning))

    with st.expander("Technical Details"):
        st.json(ml)
