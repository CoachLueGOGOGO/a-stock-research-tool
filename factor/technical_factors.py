from __future__ import annotations

import pandas as pd

from factor.common import require_columns, to_factor_long


PRICE_REQUIRED_COLUMNS = ["ts_code", "trade_date", "close"]
TECHNICAL_FACTOR_COLUMNS = [
    "ma_20",
    "ma_60",
    "ma_120",
    "close_above_ma20",
    "close_above_ma60",
    "close_above_ma120",
    "momentum_60",
    "momentum_120",
    "relative_strength_60",
]


def moving_average(price_df: pd.DataFrame, window: int) -> pd.DataFrame:
    """Compute per-stock moving average without crossing ts_code groups."""
    _validate_window(window)
    if price_df.empty:
        return pd.DataFrame(columns=[*PRICE_REQUIRED_COLUMNS, f"ma_{window}"])
    require_columns(price_df, PRICE_REQUIRED_COLUMNS, "price_df")
    data = _sorted_prices(price_df)
    data[f"ma_{window}"] = data.groupby("ts_code")["close"].transform(
        lambda series: pd.to_numeric(series, errors="coerce").rolling(window=window, min_periods=window).mean()
    )
    return data[["ts_code", "trade_date", "close", f"ma_{window}"]]


def momentum(price_df: pd.DataFrame, window: int) -> pd.DataFrame:
    """Compute per-stock window momentum as close / prior close - 1."""
    _validate_window(window)
    if price_df.empty:
        return pd.DataFrame(columns=[*PRICE_REQUIRED_COLUMNS, f"momentum_{window}"])
    require_columns(price_df, PRICE_REQUIRED_COLUMNS, "price_df")
    data = _sorted_prices(price_df)
    close = pd.to_numeric(data["close"], errors="coerce")
    data["close"] = close
    data[f"momentum_{window}"] = data.groupby("ts_code")["close"].transform(lambda series: series / series.shift(window) - 1)
    return data[["ts_code", "trade_date", "close", f"momentum_{window}"]]


def relative_strength(stock_returns_df: pd.DataFrame, benchmark_returns_df: pd.DataFrame, window: int) -> pd.DataFrame:
    """Compute stock rolling return minus benchmark rolling return."""
    _validate_window(window)
    if stock_returns_df.empty or benchmark_returns_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", f"relative_strength_{window}"])
    require_columns(stock_returns_df, ["ts_code", "trade_date", "return"], "stock_returns_df")
    require_columns(benchmark_returns_df, ["trade_date", "return"], "benchmark_returns_df")

    stocks = stock_returns_df.copy()
    bench = benchmark_returns_df.copy()
    stocks["trade_date"] = stocks["trade_date"].astype(str).str.replace("-", "", regex=False)
    bench["trade_date"] = bench["trade_date"].astype(str).str.replace("-", "", regex=False)
    stocks = stocks.sort_values(["ts_code", "trade_date"])
    bench = bench.sort_values("trade_date")
    stocks[f"stock_return_{window}"] = stocks.groupby("ts_code")["return"].transform(
        lambda series: (1 + pd.to_numeric(series, errors="coerce")).rolling(window, min_periods=window).apply(lambda x: x.prod() - 1)
    )
    bench[f"benchmark_return_{window}"] = (1 + pd.to_numeric(bench["return"], errors="coerce")).rolling(
        window, min_periods=window
    ).apply(lambda x: x.prod() - 1)
    merged = stocks.merge(bench[["trade_date", f"benchmark_return_{window}"]], on="trade_date", how="left")
    merged[f"relative_strength_{window}"] = merged[f"stock_return_{window}"] - merged[f"benchmark_return_{window}"]
    return merged[["ts_code", "trade_date", f"relative_strength_{window}"]]


def compute_technical_factors(price_df: pd.DataFrame, benchmark_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Compute moving-average, momentum, and optional benchmark relative-strength factors."""
    if price_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", *TECHNICAL_FACTOR_COLUMNS])
    require_columns(price_df, PRICE_REQUIRED_COLUMNS, "price_df")
    data = _sorted_prices(price_df)
    data["close"] = pd.to_numeric(data["close"], errors="coerce")
    for window in [20, 60, 120]:
        data[f"ma_{window}"] = data.groupby("ts_code")["close"].transform(
            lambda series, w=window: series.rolling(window=w, min_periods=w).mean()
        )
        data[f"close_above_ma{window}"] = (data["close"] > data[f"ma_{window}"]).where(data[f"ma_{window}"].notna())
    for window in [60, 120]:
        data[f"momentum_{window}"] = data.groupby("ts_code")["close"].transform(lambda series, w=window: series / series.shift(w) - 1)
    data["relative_strength_60"] = pd.NA
    if benchmark_df is not None and not benchmark_df.empty:
        require_columns(benchmark_df, ["trade_date", "close"], "benchmark_df")
        stock_returns = data[["ts_code", "trade_date", "close"]].copy()
        stock_returns["return"] = stock_returns.groupby("ts_code")["close"].pct_change()
        bench = benchmark_df.copy()
        bench["trade_date"] = bench["trade_date"].astype(str).str.replace("-", "", regex=False)
        bench = bench.sort_values("trade_date")
        bench["return"] = pd.to_numeric(bench["close"], errors="coerce").pct_change()
        rs = relative_strength(stock_returns[["ts_code", "trade_date", "return"]], bench[["trade_date", "return"]], 60)
        data = data.drop(columns=["relative_strength_60"]).merge(rs, on=["ts_code", "trade_date"], how="left")
    return data[["ts_code", "trade_date", *TECHNICAL_FACTOR_COLUMNS]]


def compute_technical_factor_values(price_df: pd.DataFrame, benchmark_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Compute technical factors and return canonical long factor_values rows."""
    wide = compute_technical_factors(price_df, benchmark_df)
    return to_factor_long(wide, ["ts_code", "trade_date"], TECHNICAL_FACTOR_COLUMNS)


def _sorted_prices(price_df: pd.DataFrame) -> pd.DataFrame:
    data = price_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    return data.sort_values(["ts_code", "trade_date"]).reset_index(drop=True)


def _validate_window(window: int) -> None:
    if window <= 0:
        raise ValueError("window must be positive")
