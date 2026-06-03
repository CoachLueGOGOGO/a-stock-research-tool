from __future__ import annotations

import pandas as pd

from factor.common import require_columns


def percentile_score(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Return 0-100 percentile scores, preserving missing values."""
    numeric = pd.to_numeric(series, errors="coerce")
    valid_count = int(numeric.notna().sum())
    if valid_count == 0:
        return pd.Series(pd.NA, index=series.index, dtype="Float64")
    if valid_count == 1:
        return pd.Series(100.0, index=series.index).where(numeric.notna())
    ranks = numeric.rank(method="average", ascending=True)
    if higher_is_better:
        scores = (ranks - 1) / (valid_count - 1) * 100
    else:
        scores = (valid_count - ranks) / (valid_count - 1) * 100
    return scores.where(numeric.notna())


def zscore(series: pd.Series) -> pd.Series:
    """Return z-scores, preserving NaN and using 0 for stable single-value columns."""
    numeric = pd.to_numeric(series, errors="coerce")
    std = numeric.std()
    if numeric.notna().sum() == 0:
        return pd.Series(pd.NA, index=series.index, dtype="Float64")
    if pd.isna(std) or std == 0:
        return pd.Series(0.0, index=series.index).where(numeric.notna())
    return (numeric - numeric.mean()) / std


def minmax_score(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Return 0-100 min-max scores, preserving NaN and stabilizing single values at 50."""
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.notna().sum() == 0:
        return pd.Series(pd.NA, index=series.index, dtype="Float64")
    minimum = numeric.min()
    maximum = numeric.max()
    if maximum == minimum:
        return pd.Series(50.0, index=series.index).where(numeric.notna())
    scores = (numeric - minimum) / (maximum - minimum) * 100
    if not higher_is_better:
        scores = 100 - scores
    return scores.where(numeric.notna())


def normalize_factor_values(factor_df: pd.DataFrame, factor_direction_map: dict[str, bool]) -> pd.DataFrame:
    """Normalize long factor values into factor_score rows."""
    if factor_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", "factor_name", "factor_value", "factor_score"])
    require_columns(factor_df, ["ts_code", "trade_date", "factor_name", "factor_value"], "factor_df")
    data = factor_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    data["factor_value"] = pd.to_numeric(data["factor_value"], errors="coerce")
    pieces = []
    for (trade_date, factor_name), group in data.groupby(["trade_date", "factor_name"], sort=False):
        higher_is_better = factor_direction_map.get(str(factor_name), True)
        scored = group.copy()
        scored["factor_score"] = percentile_score(scored["factor_value"], higher_is_better=higher_is_better)
        pieces.append(scored)
    return pd.concat(pieces, ignore_index=True) if pieces else data.assign(factor_score=pd.NA)


def handle_missing_scores(scores: pd.Series, policy: str = "renormalize", neutral_score: float = 50.0) -> pd.Series:
    """Handle missing normalized scores according to a configured policy."""
    if policy == "renormalize":
        return scores
    if policy == "neutral":
        return scores.fillna(neutral_score)
    if policy == "drop":
        return scores.dropna()
    raise ValueError(f"Unsupported missing score policy: {policy}")


def min_max_normalize(values: list[float | None]) -> list[float | None]:
    """Backward-compatible list-based helper from the step-2 skeleton."""
    series = pd.Series(values, dtype="float64")
    result = minmax_score(series)
    return [None if pd.isna(value) else float(value) for value in result.tolist()]
