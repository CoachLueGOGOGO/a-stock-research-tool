from __future__ import annotations

import pandas as pd

from factor.common import safe_percentile_rank, to_factor_long, winsorize_series, require_columns


VALUATION_REQUIRED_COLUMNS = ["ts_code", "trade_date", "pe", "pb", "ps", "dv_ratio"]
VALUATION_FACTOR_COLUMNS = [
    "pe",
    "pb",
    "ps",
    "dv_ratio",
    "pe_percentile",
    "pb_percentile",
    "ps_percentile",
    "industry_pe_percentile",
    "industry_pb_percentile",
]


def compute_valuation_factors(daily_basic_df: pd.DataFrame, stocks_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Compute valuation raw values and market/industry percentile factors.

    Negative PE is treated as abnormal and excluded from PE percentile ranking,
    instead of being interpreted as cheap valuation.
    """
    if daily_basic_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", *VALUATION_FACTOR_COLUMNS])
    require_columns(daily_basic_df, VALUATION_REQUIRED_COLUMNS, "daily_basic_df")

    data = daily_basic_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    for column in ["pe", "pb", "ps", "dv_ratio"]:
        data[column] = pd.to_numeric(data[column], errors="coerce")

    data["pe_for_rank"] = data["pe"].where(data["pe"] > 0)
    data["pb_for_rank"] = data["pb"].where(data["pb"] > 0)
    data["ps_for_rank"] = data["ps"].where(data["ps"] > 0)
    data["pe_percentile"] = data.groupby("trade_date")["pe_for_rank"].transform(
        lambda series: safe_percentile_rank(winsorize_series(series), higher_is_better=False)
    )
    data["pb_percentile"] = data.groupby("trade_date")["pb_for_rank"].transform(
        lambda series: safe_percentile_rank(winsorize_series(series), higher_is_better=False)
    )
    data["ps_percentile"] = data.groupby("trade_date")["ps_for_rank"].transform(
        lambda series: safe_percentile_rank(winsorize_series(series), higher_is_better=False)
    )

    if stocks_df is not None and not stocks_df.empty:
        require_columns(stocks_df, ["ts_code", "industry"], "stocks_df")
        data = data.merge(stocks_df[["ts_code", "industry"]], on="ts_code", how="left")
        data["industry_pe_percentile"] = data.groupby(["trade_date", "industry"])["pe_for_rank"].transform(
            lambda series: safe_percentile_rank(winsorize_series(series), higher_is_better=False)
        )
        data["industry_pb_percentile"] = data.groupby(["trade_date", "industry"])["pb_for_rank"].transform(
            lambda series: safe_percentile_rank(winsorize_series(series), higher_is_better=False)
        )
    else:
        data["industry_pe_percentile"] = pd.NA
        data["industry_pb_percentile"] = pd.NA

    return data[["ts_code", "trade_date", *VALUATION_FACTOR_COLUMNS]].copy()


def compute_valuation_factor_values(daily_basic_df: pd.DataFrame, stocks_df: pd.DataFrame | None = None) -> pd.DataFrame:
    """Compute valuation factors and return canonical long factor_values rows."""
    wide = compute_valuation_factors(daily_basic_df, stocks_df)
    return to_factor_long(wide, ["ts_code", "trade_date"], VALUATION_FACTOR_COLUMNS)
