from __future__ import annotations

import pandas as pd

from factor.common import require_columns, standardize_trade_date, to_factor_long


FINANCIAL_REQUIRED_COLUMNS = [
    "ts_code",
    "report_period",
    "announcement_date",
    "roe",
    "revenue_growth",
    "profit_growth",
    "gross_margin",
    "net_margin",
    "debt_to_assets",
    "operating_cash_flow",
    "goodwill",
]

FUNDAMENTAL_FACTOR_COLUMNS = [
    "roe",
    "revenue_growth",
    "profit_growth",
    "gross_margin",
    "net_margin",
    "debt_to_assets",
    "operating_cash_flow",
    "goodwill_to_assets",
]


def get_latest_available_financials(financial_df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    """Return each stock's latest financial row with announcement_date <= trade_date.

    This function explicitly excludes future announcements, preventing financial
    look-ahead in later screening or backtest code.
    """
    if financial_df.empty:
        return pd.DataFrame(columns=financial_df.columns)
    require_columns(financial_df, ["ts_code", "report_period", "announcement_date"], "financial_df")
    normalized_trade_date = str(trade_date).replace("-", "")
    data = standardize_trade_date(financial_df, "announcement_date")
    data["report_period_sort"] = data["report_period"].astype(str).str.replace("-", "", regex=False)
    available = data.loc[data["announcement_date"] <= normalized_trade_date].copy()
    if available.empty:
        return available.drop(columns=["report_period_sort"], errors="ignore")
    available = available.sort_values(["ts_code", "report_period_sort", "announcement_date"])
    latest = available.groupby("ts_code", as_index=False).tail(1)
    return latest.drop(columns=["report_period_sort"], errors="ignore").reset_index(drop=True)


def compute_fundamental_factors(financial_df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    """Compute fundamental factors from latest visible financial indicators."""
    if financial_df.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", *FUNDAMENTAL_FACTOR_COLUMNS])
    require_columns(financial_df, FINANCIAL_REQUIRED_COLUMNS, "financial_df")
    latest = get_latest_available_financials(financial_df, trade_date)
    if latest.empty:
        return pd.DataFrame(columns=["ts_code", "trade_date", *FUNDAMENTAL_FACTOR_COLUMNS])

    result = latest[["ts_code"]].copy()
    result["trade_date"] = str(trade_date).replace("-", "")
    for column in FUNDAMENTAL_FACTOR_COLUMNS:
        if column == "goodwill_to_assets":
            # TODO: compute when total_assets is available in financial data.
            result[column] = pd.NA
        else:
            result[column] = pd.to_numeric(latest[column], errors="coerce")
    return result


def compute_fundamental_factor_values(financial_df: pd.DataFrame, trade_date: str) -> pd.DataFrame:
    """Compute fundamental factors and return canonical long factor_values rows."""
    wide = compute_fundamental_factors(financial_df, trade_date)
    return to_factor_long(wide, ["ts_code", "trade_date"], FUNDAMENTAL_FACTOR_COLUMNS)
