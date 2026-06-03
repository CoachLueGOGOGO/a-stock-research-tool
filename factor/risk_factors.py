from __future__ import annotations

import pandas as pd

from factor.common import require_columns, to_factor_long


RISK_FACTOR_COLUMNS = [
    "volatility_60",
    "volatility_120",
    "max_drawdown_120",
    "avg_amount_20",
    "low_liquidity_flag",
    "missing_factor_ratio",
]


def volatility(price_df: pd.DataFrame, window: int) -> pd.DataFrame:
    """Compute rolling volatility of daily returns by stock."""
    _validate_window(window)
    if price_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", f"volatility_{window}"])
    require_columns(price_df, ["ts_code", "trade_date", "close"], "price_df")
    data = _sorted_prices(price_df)
    data["close"] = pd.to_numeric(data["close"], errors="coerce")
    data["return"] = data.groupby("ts_code")["close"].pct_change()
    data[f"volatility_{window}"] = data.groupby("ts_code")["return"].transform(
        lambda series: series.rolling(window=window, min_periods=window).std()
    )
    return data[["ts_code", "trade_date", f"volatility_{window}"]]


def max_drawdown(price_df: pd.DataFrame, window: int) -> pd.DataFrame:
    """Compute rolling maximum drawdown by stock."""
    _validate_window(window)
    if price_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", f"max_drawdown_{window}"])
    require_columns(price_df, ["ts_code", "trade_date", "close"], "price_df")
    data = _sorted_prices(price_df)
    data["close"] = pd.to_numeric(data["close"], errors="coerce")
    data[f"max_drawdown_{window}"] = data.groupby("ts_code")["close"].transform(
        lambda series: series.rolling(window=window, min_periods=window).apply(_window_max_drawdown, raw=False)
    )
    return data[["ts_code", "trade_date", f"max_drawdown_{window}"]]


def liquidity_risk(price_df: pd.DataFrame, window: int, amount_threshold: float) -> pd.DataFrame:
    """Compute average amount and low-liquidity flag by stock."""
    _validate_window(window)
    if price_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", f"avg_amount_{window}", "low_liquidity_flag"])
    require_columns(price_df, ["ts_code", "trade_date", "amount"], "price_df")
    data = _sorted_prices(price_df)
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce")
    data[f"avg_amount_{window}"] = data.groupby("ts_code")["amount"].transform(
        lambda series: series.rolling(window=window, min_periods=window).mean()
    )
    data["low_liquidity_flag"] = (data[f"avg_amount_{window}"] < amount_threshold).where(data[f"avg_amount_{window}"].notna())
    return data[["ts_code", "trade_date", f"avg_amount_{window}", "low_liquidity_flag"]]


def missing_factor_ratio(factor_df: pd.DataFrame) -> pd.DataFrame:
    """Compute missing factor-value ratio for each stock/date."""
    if factor_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", "missing_factor_ratio"])
    require_columns(factor_df, ["ts_code", "trade_date", "factor_name", "factor_value"], "factor_df")
    data = factor_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    result = (
        data.assign(is_missing=data["factor_value"].isna())
        .groupby(["ts_code", "trade_date"], as_index=False)["is_missing"]
        .mean()
        .rename(columns={"is_missing": "missing_factor_ratio"})
    )
    return result


def compute_risk_factors(
    price_df: pd.DataFrame,
    factor_df: pd.DataFrame | None = None,
    config: dict | None = None,
) -> pd.DataFrame:
    """Compute risk factors from prices and optional already-computed factor values."""
    if price_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", *RISK_FACTOR_COLUMNS])
    require_columns(price_df, ["ts_code", "trade_date", "close", "amount"], "price_df")
    threshold = float((config or {}).get("amount_threshold", 0))
    data = _sorted_prices(price_df)[["ts_code", "trade_date"]].copy()
    for frame in [
        volatility(price_df, 60),
        volatility(price_df, 120),
        max_drawdown(price_df, 120),
        liquidity_risk(price_df, 20, threshold),
    ]:
        data = data.merge(frame, on=["ts_code", "trade_date"], how="left")
    data["missing_factor_ratio"] = pd.NA
    if factor_df is not None and not factor_df.empty:
        missing = missing_factor_ratio(factor_df)
        data = data.drop(columns=["missing_factor_ratio"]).merge(missing, on=["ts_code", "trade_date"], how="left")
    return data[["ts_code", "trade_date", *RISK_FACTOR_COLUMNS]]


def compute_risk_factor_values(
    price_df: pd.DataFrame,
    factor_df: pd.DataFrame | None = None,
    config: dict | None = None,
) -> pd.DataFrame:
    """Compute risk factors and return canonical long factor_values rows."""
    wide = compute_risk_factors(price_df, factor_df, config)
    return to_factor_long(wide, ["ts_code", "trade_date"], RISK_FACTOR_COLUMNS)


def _window_max_drawdown(values: pd.Series) -> float:
    running_max = values.cummax()
    drawdown = values / running_max - 1
    return float(drawdown.min())


def _sorted_prices(price_df: pd.DataFrame) -> pd.DataFrame:
    data = price_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    return data.sort_values(["ts_code", "trade_date"]).reset_index(drop=True)


def _validate_window(window: int) -> None:
    if window <= 0:
        raise ValueError("window must be positive")
