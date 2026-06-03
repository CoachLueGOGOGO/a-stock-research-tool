from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from factor.common import require_columns


@dataclass(frozen=True)
class FilterResult:
    eligible: pd.DataFrame
    excluded: pd.DataFrame


def filter_stocks_by_status(
    stocks_df: pd.DataFrame,
    exclude_st: bool = True,
    exclude_delisting_risk: bool = True,
) -> FilterResult:
    """Filter ST and delisting-risk stocks while recording exclusion reasons."""
    if stocks_df.empty:
        return _empty_result(stocks_df)
    require_columns(stocks_df, ["ts_code", "name", "is_st", "status"], "stocks_df")
    excluded_parts = []
    mask = pd.Series(False, index=stocks_df.index)
    if exclude_st:
        st_mask = stocks_df["is_st"].astype(str).isin(["1", "true", "True"]) | stocks_df["name"].astype(str).str.contains("ST", na=False)
        excluded_parts.append(_excluded(stocks_df.loc[st_mask], "st"))
        mask = mask | st_mask
    if exclude_delisting_risk:
        status_text = stocks_df["status"].astype(str)
        delist_mask = status_text.str.contains("退|delist|Delist", na=False)
        excluded_parts.append(_excluded(stocks_df.loc[delist_mask], "delisting_risk"))
        mask = mask | delist_mask
    return FilterResult(stocks_df.loc[~mask].copy(), _concat_excluded(excluded_parts))


def filter_by_listed_days(stocks_df: pd.DataFrame, trade_date: str, min_listed_days: int) -> FilterResult:
    """Filter stocks whose listed calendar days are below the configured threshold."""
    if stocks_df.empty:
        return _empty_result(stocks_df)
    require_columns(stocks_df, ["ts_code", "list_date"], "stocks_df")
    trade_dt = pd.to_datetime(_date_text(trade_date), format="%Y%m%d")
    listed_dt = pd.to_datetime(stocks_df["list_date"].astype(str).str.replace("-", "", regex=False), format="%Y%m%d", errors="coerce")
    listed_days = (trade_dt - listed_dt).dt.days
    mask = listed_dt.isna() | (listed_days < min_listed_days)
    return FilterResult(stocks_df.loc[~mask].copy(), _excluded(stocks_df.loc[mask], "listed_days"))


def filter_by_liquidity(price_df: pd.DataFrame, trade_date: str, min_avg_amount_20d: float) -> FilterResult:
    """Keep stocks whose latest 20 rows up to trade_date meet the amount threshold."""
    if price_df.empty:
        return FilterResult(pd.DataFrame(columns=["ts_code"]), pd.DataFrame(columns=["ts_code", "filter_reason"]))
    require_columns(price_df, ["ts_code", "trade_date", "amount"], "price_df")
    cutoff = _date_text(trade_date)
    data = price_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    data["amount"] = pd.to_numeric(data["amount"], errors="coerce")
    data = data.loc[data["trade_date"] <= cutoff].sort_values(["ts_code", "trade_date"])
    rows = []
    for ts_code, group in data.groupby("ts_code"):
        recent = group.tail(20)
        avg_amount = recent["amount"].mean() if len(recent) >= 20 else pd.NA
        rows.append({"ts_code": ts_code, "avg_amount_20": avg_amount})
    result = pd.DataFrame(rows)
    if result.empty:
        return FilterResult(pd.DataFrame(columns=["ts_code", "avg_amount_20"]), pd.DataFrame(columns=["ts_code", "filter_reason"]))
    mask = result["avg_amount_20"].isna() | (result["avg_amount_20"] < min_avg_amount_20d)
    return FilterResult(result.loc[~mask].copy(), _excluded(result.loc[mask], "liquidity"))


def filter_by_industry(stocks_df: pd.DataFrame, allowed_industries: list[str] | None) -> FilterResult:
    """Filter stocks by optional industry allow-list."""
    if stocks_df.empty or not allowed_industries:
        return _empty_result(stocks_df, all_eligible=True)
    require_columns(stocks_df, ["ts_code", "industry"], "stocks_df")
    mask = stocks_df["industry"].isin(allowed_industries)
    return FilterResult(stocks_df.loc[mask].copy(), _excluded(stocks_df.loc[~mask], "industry"))


def filter_by_market_value(
    daily_basic_df: pd.DataFrame,
    trade_date: str,
    min_total_mv: float | None = None,
    max_total_mv: float | None = None,
) -> FilterResult:
    """Filter same-day market values by configured range."""
    if daily_basic_df.empty:
        return FilterResult(pd.DataFrame(columns=["ts_code"]), pd.DataFrame(columns=["ts_code", "filter_reason"]))
    require_columns(daily_basic_df, ["ts_code", "trade_date", "total_mv"], "daily_basic_df")
    data = daily_basic_df.copy()
    data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
    same_day = data.loc[data["trade_date"] == _date_text(trade_date)].copy()
    same_day["total_mv"] = pd.to_numeric(same_day["total_mv"], errors="coerce")
    mask = same_day["total_mv"].isna()
    if min_total_mv is not None:
        mask = mask | (same_day["total_mv"] < float(min_total_mv))
    if max_total_mv is not None:
        mask = mask | (same_day["total_mv"] > float(max_total_mv))
    return FilterResult(same_day.loc[~mask].copy(), _excluded(same_day.loc[mask], "market_value"))


def combine_filters(
    stocks_df: pd.DataFrame,
    price_df: pd.DataFrame,
    daily_basic_df: pd.DataFrame,
    trade_date: str,
    config: dict,
) -> FilterResult:
    """Apply all stock-pool filters and accumulate exclusion reasons."""
    if stocks_df.empty:
        return _empty_result(stocks_df)
    require_columns(stocks_df, ["ts_code"], "stocks_df")
    eligible = stocks_df.copy()
    excluded_parts: list[pd.DataFrame] = []

    status_result = filter_stocks_by_status(eligible, config.get("exclude_st", True), config.get("exclude_delisting_risk", True))
    excluded_parts.append(status_result.excluded)
    eligible = eligible.loc[eligible["ts_code"].isin(status_result.eligible["ts_code"])].copy()

    listed_result = filter_by_listed_days(eligible, trade_date, int(config.get("min_listed_days", 250)))
    excluded_parts.append(listed_result.excluded)
    eligible = eligible.loc[eligible["ts_code"].isin(listed_result.eligible["ts_code"])].copy()

    industry_result = filter_by_industry(eligible, config.get("allowed_industries") or config.get("industries") or [])
    excluded_parts.append(industry_result.excluded)
    eligible = eligible.loc[eligible["ts_code"].isin(industry_result.eligible["ts_code"])].copy()

    liquidity_result = filter_by_liquidity(price_df, trade_date, float(config.get("min_avg_amount_20d", 0)))
    excluded_parts.append(liquidity_result.excluded)
    eligible = eligible.loc[eligible["ts_code"].isin(liquidity_result.eligible["ts_code"])].copy()

    market_value_result = filter_by_market_value(daily_basic_df, trade_date, config.get("min_total_mv"), config.get("max_total_mv"))
    excluded_parts.append(market_value_result.excluded)
    eligible = eligible.loc[eligible["ts_code"].isin(market_value_result.eligible["ts_code"])].copy()
    return FilterResult(eligible.reset_index(drop=True), _concat_excluded(excluded_parts))


def _excluded(frame: pd.DataFrame, reason: str) -> pd.DataFrame:
    if frame.empty:
        return pd.DataFrame(columns=["ts_code", "filter_reason"])
    require_columns(frame, ["ts_code"], "excluded frame")
    return pd.DataFrame({"ts_code": frame["ts_code"].astype(str).values, "filter_reason": reason})


def _concat_excluded(parts: list[pd.DataFrame]) -> pd.DataFrame:
    valid = [part for part in parts if part is not None and not part.empty]
    if not valid:
        return pd.DataFrame(columns=["ts_code", "filter_reason"])
    return pd.concat(valid, ignore_index=True).drop_duplicates(["ts_code", "filter_reason"])


def _empty_result(frame: pd.DataFrame, all_eligible: bool = False) -> FilterResult:
    return FilterResult(frame.copy() if all_eligible else frame.copy(), pd.DataFrame(columns=["ts_code", "filter_reason"]))


def _date_text(value: str) -> str:
    return str(value).replace("-", "")[:8]
