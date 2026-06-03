from __future__ import annotations

from typing import Iterable

import pandas as pd


def require_columns(df: pd.DataFrame, columns: Iterable[str], context: str) -> None:
    """Raise a clear error when required columns are missing."""
    missing = [column for column in columns if column not in df.columns]
    if missing:
        raise ValueError(f"{context} is missing required columns: {missing}")


def standardize_trade_date(df: pd.DataFrame, date_col: str = "trade_date") -> pd.DataFrame:
    """Return a copy with the date column normalized to YYYYMMDD strings."""
    if df.empty:
        return df.copy()
    require_columns(df, [date_col], "standardize_trade_date")
    result = df.copy()
    result[date_col] = result[date_col].map(_normalize_date)
    return result


def to_factor_long(df: pd.DataFrame, id_cols: list[str], factor_columns: list[str]) -> pd.DataFrame:
    """Convert a wide factor table into the canonical factor_values long format."""
    if df.empty:
        return pd.DataFrame(columns=[*id_cols, "factor_name", "factor_value"])
    require_columns(df, [*id_cols, *factor_columns], "to_factor_long")
    return df.melt(
        id_vars=id_cols,
        value_vars=factor_columns,
        var_name="factor_name",
        value_name="factor_value",
    )


def safe_percentile_rank(series: pd.Series, higher_is_better: bool = True) -> pd.Series:
    """Compute 0-100 percentile scores while preserving NaN values.

    The best value maps to 100 and the worst value maps to 0. For a single
    valid observation, the score is 100 because there is no worse peer.
    """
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


def winsorize_series(series: pd.Series, lower: float = 0.01, upper: float = 0.99) -> pd.Series:
    """Clip numeric values to quantile bounds while preserving NaN values."""
    if not 0 <= lower <= upper <= 1:
        raise ValueError("winsorize bounds must satisfy 0 <= lower <= upper <= 1")
    numeric = pd.to_numeric(series, errors="coerce")
    if numeric.dropna().empty:
        return numeric
    if numeric.dropna().size < 10:
        return numeric
    lower_value = numeric.quantile(lower)
    upper_value = numeric.quantile(upper)
    return numeric.clip(lower=lower_value, upper=upper_value)


def ensure_factor_frame_columns() -> list[str]:
    """Return the canonical minimum factor output columns."""
    return ["ts_code", "trade_date", "factor_name", "factor_value"]


def _normalize_date(value: object) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    if not text:
        return None
    digits = text.replace("-", "").replace("/", "")
    if len(digits) >= 8 and digits[:8].isdigit():
        return digits[:8]
    return text
