"""Specific findings about the target: which groups of rows have the highest and lowest values."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
from scipy.stats import mannwhitneyu

from app.core.constants import InsightCandidateConstants as Limits
from app.schemas.insight_candidates import InsightCandidate


@dataclass
class _Group:
    label: str
    values: pd.Series  # target values (regression) or 0/1 focus-class flags (classification)


def target_driver_candidates(
    dataframe: pd.DataFrame,
    target_column: str,
    task_type: str | None = None,
) -> list[InsightCandidate]:
    """Compare the target between the highest and lowest group of each column; keep clear gaps."""

    if target_column not in dataframe.columns:
        return []
    rows = dataframe[dataframe[target_column].notna()]
    target = rows[target_column]
    if target.nunique() < 2:
        return []

    regression = (task_type or ("regression" if pd.api.types.is_numeric_dtype(target) else "classification")) == "regression"
    if regression:
        if not pd.api.types.is_numeric_dtype(target):
            return []
        outcome, focus = target.astype(float), None
    else:
        # The rarer of the two most common classes is usually the one people care about (churned, defaulted).
        focus = target.value_counts().index[:2][-1]
        outcome = (target == focus).astype(float)

    spread = outcome.std()
    if not spread:
        return []

    found = []
    for column in rows.columns:
        if column == target_column:
            continue
        comparison = _compare(rows[column], outcome, regression)
        if comparison is None:
            continue
        low, high, kind, p_value = comparison
        high_value, low_value = _summary(high.values, regression), _summary(low.values, regression)
        effect = abs(high_value - low_value) / spread
        found.append((effect, _candidate(target_column, column, kind, high, low, high_value, low_value, p_value, regression, focus)))

    found.sort(key=lambda item: item[0], reverse=True)
    return [candidate for _, candidate in found[: Limits.MAX_TARGET_DRIVERS]]


def _compare(column: pd.Series, outcome: pd.Series, regression: bool):
    """Return (lowest group, highest group, kind, p-value) when the gap between them is clear."""

    present = column.notna()
    column, outcome = column[present], outcome[present]
    distinct = column.nunique()
    if distinct < 2:
        return None

    if pd.api.types.is_numeric_dtype(column) and not pd.api.types.is_bool_dtype(column) and distinct > Limits.MAX_DISCRETE_NUMERIC_LEVELS:
        q1, q3 = column.quantile(0.25), column.quantile(0.75)
        if q1 == q3:
            return None
        low = _Group(_number(q1), outcome[column <= q1])
        high = _Group(_number(q3), outcome[column >= q3])
        groups, kind = [low, high], ("quartiles", q1, q3)
    else:
        if distinct > Limits.MAX_CATEGORY_LEVELS:
            return None
        labels = column.map(_label)
        groups = [_Group(label, outcome[labels == label]) for label in labels.unique()]
        kind = ("categories", None, None)

    groups = [group for group in groups if len(group.values) >= Limits.MIN_GROUP_SIZE]
    if len(groups) < 2:
        return None
    if kind[0] == "categories":
        groups.sort(key=lambda group: _summary(group.values, regression))
        low, high = groups[0], groups[-1]
    else:
        # Keep quartile order even when the top quarter has the lower target: that is the finding.
        low, high = groups

    low_value, high_value = _summary(low.values, regression), _summary(high.values, regression)
    gap = abs(high_value - low_value)
    if regression:
        base = min(abs(low_value), abs(high_value))
        if base == 0 or gap / base < Limits.MIN_RELATIVE_DIFFERENCE:
            return None
    elif gap < Limits.MIN_RATE_DIFFERENCE:
        return None

    p_value = float(mannwhitneyu(high.values, low.values).pvalue)
    if p_value > Limits.MAX_P_VALUE:
        return None
    return low, high, kind, p_value


def _candidate(target_column, column, kind, high, low, high_value, low_value, p_value, regression, focus) -> InsightCandidate:
    evidence = {
        "column": column,
        "high_group": high.label,
        "low_group": low.label,
        "high_value": high_value,
        "low_value": low_value,
        "high_count": len(high.values),
        "low_count": len(low.values),
        "p_value": p_value,
    }
    measure = f"median {target_column}" if regression else f"share of {target_column} = {focus}"
    show = _number if regression else (lambda value: f"{value:.0%}")
    if regression:
        evidence["difference_share"] = (high_value - low_value) / abs(low_value)
        change = f" ({evidence['difference_share']:+.0%})"
    else:
        evidence["focus_class"] = str(focus)
        change = ""

    if kind[0] == "quartiles":
        _, q1, q3 = kind
        evidence.update({"lower_quartile": q1, "upper_quartile": q3})
        direction = "higher" if high_value > low_value else "lower"
        title = f"Higher {column} goes with {direction} {target_column}"
        description = (
            f"Rows in the top quarter of {column} ({column} ≥ {_number(q3)}) have {measure} "
            f"{show(high_value)}, vs {show(low_value)} in the bottom quarter "
            f"({column} ≤ {_number(q1)}){change}."
        )
    else:
        title = f"{target_column} is highest when {column} is {high.label}"
        description = (
            f"The {measure} is {show(high_value)} when {column} is {high.label}, "
            f"vs {show(low_value)} when it is {low.label}{change}."
        )
    return InsightCandidate(
        title=title[:1].upper() + title[1:],
        description=description,
        source="target_drivers",
        priority="info",
        evidence=evidence,
    )


def _summary(values: pd.Series, regression: bool) -> float:
    return float(values.median() if regression else values.mean())


def _label(value) -> str:
    return _number(value) if isinstance(value, float) else str(value)


def _number(value: float) -> str:
    value = float(value)
    if value == int(value) or abs(value) >= 100:
        return f"{value:,.0f}"
    return f"{value:,.2f}"
