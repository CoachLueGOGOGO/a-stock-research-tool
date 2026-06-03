from __future__ import annotations

import pandas as pd
import pytest

from screener.filters import (
    combine_filters,
    filter_by_industry,
    filter_by_liquidity,
    filter_by_listed_days,
    filter_by_market_value,
    filter_stocks_by_status,
)


def test_st_stock_is_excluded() -> None:
    result = filter_stocks_by_status(_stocks())
    assert "ST1" not in result.eligible["ts_code"].tolist()
    assert _reason_for(result.excluded, "ST1") == "st"


def test_delisting_risk_stock_is_excluded() -> None:
    result = filter_stocks_by_status(_stocks())
    assert "DL1" not in result.eligible["ts_code"].tolist()
    assert _reason_for(result.excluded, "DL1") == "delisting_risk"


def test_listed_days_filter() -> None:
    result = filter_by_listed_days(_stocks(), "20240131", 250)
    assert "NEW1" not in result.eligible["ts_code"].tolist()
    assert _reason_for(result.excluded, "NEW1") == "listed_days"


def test_liquidity_filter() -> None:
    prices = pd.concat([_price_rows("OK1", 100_000_000), _price_rows("LOW1", 1_000_000)], ignore_index=True)
    result = filter_by_liquidity(prices, "20240131", 50_000_000)
    assert "OK1" in result.eligible["ts_code"].tolist()
    assert _reason_for(result.excluded, "LOW1") == "liquidity"


def test_industry_filter() -> None:
    result = filter_by_industry(_stocks(), ["银行"])
    assert set(result.eligible["industry"]) == {"银行"}
    assert "industry" in set(result.excluded["filter_reason"])


def test_market_value_filter() -> None:
    basics = pd.DataFrame(
        {
            "ts_code": ["A", "B", "C"],
            "trade_date": ["20240131"] * 3,
            "total_mv": [10, 50, 100],
        }
    )
    result = filter_by_market_value(basics, "20240131", min_total_mv=20, max_total_mv=80)
    assert result.eligible["ts_code"].tolist() == ["B"]
    assert set(result.excluded["ts_code"]) == {"A", "C"}


def test_combine_filters_records_reasons() -> None:
    result = combine_filters(
        _stocks(),
        pd.concat([_price_rows("OK1", 100_000_000), _price_rows("LOW1", 1_000_000)], ignore_index=True),
        pd.DataFrame({"ts_code": ["OK1", "LOW1"], "trade_date": ["20240131", "20240131"], "total_mv": [50, 50]}),
        "20240131",
        {
            "exclude_st": True,
            "exclude_delisting_risk": True,
            "min_listed_days": 250,
            "min_avg_amount_20d": 50_000_000,
            "allowed_industries": [],
        },
    )
    assert "OK1" in result.eligible["ts_code"].tolist()
    assert {"st", "delisting_risk", "listed_days", "liquidity"}.issubset(set(result.excluded["filter_reason"]))


def test_missing_required_field_raises_clear_error() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        filter_stocks_by_status(pd.DataFrame({"ts_code": ["A"]}))


def _stocks() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts_code": ["OK1", "ST1", "DL1", "NEW1", "LOW1"],
            "name": ["正常", "样例ST", "退市样例", "新股", "低流动"],
            "is_st": [0, 1, 0, 0, 0],
            "status": ["上市", "上市", "退市风险", "上市", "上市"],
            "list_date": ["20000101", "20000101", "20000101", "20240101", "20000101"],
            "industry": ["银行", "医药", "银行", "电力设备", "地产"],
        }
    )


def _price_rows(ts_code: str, amount: float) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts_code": [ts_code] * 20,
            "trade_date": [f"202401{i + 1:02d}" for i in range(20)],
            "amount": [amount] * 20,
        }
    )


def _reason_for(excluded: pd.DataFrame, ts_code: str) -> str:
    return excluded.loc[excluded["ts_code"] == ts_code, "filter_reason"].iloc[0]
