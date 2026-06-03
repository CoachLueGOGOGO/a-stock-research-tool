from __future__ import annotations

import pandas as pd
import pytest

from factor.common import to_factor_long
from factor.fundamental_factors import compute_fundamental_factors, get_latest_available_financials
from factor.risk_factors import liquidity_risk, max_drawdown, missing_factor_ratio, volatility
from factor.technical_factors import momentum, moving_average
from factor.valuation_factors import compute_valuation_factors


def test_moving_average_calculation() -> None:
    prices = _price_frame(["A"], periods=5, closes=[1, 2, 3, 4, 5])
    result = moving_average(prices, 3)
    assert pd.isna(result.loc[0, "ma_3"])
    assert result.loc[4, "ma_3"] == 4


def test_momentum_calculation() -> None:
    prices = _price_frame(["A"], periods=4, closes=[10, 12, 15, 20])
    result = momentum(prices, 2)
    assert pytest.approx(result.loc[2, "momentum_2"]) == 0.5
    assert pytest.approx(result.loc[3, "momentum_2"]) == 20 / 12 - 1


def test_multi_stock_rolling_does_not_cross_symbols() -> None:
    prices = pd.concat(
        [
            _price_frame(["A"], periods=3, closes=[1, 2, 3]),
            _price_frame(["B"], periods=3, closes=[100, 200, 300]),
        ],
        ignore_index=True,
    )
    result = moving_average(prices, 2)
    stock_b_first = result.loc[result["ts_code"] == "B"].iloc[0]
    stock_b_second = result.loc[result["ts_code"] == "B"].iloc[1]
    assert pd.isna(stock_b_first["ma_2"])
    assert stock_b_second["ma_2"] == 150


def test_volatility_calculation() -> None:
    prices = _price_frame(["A"], periods=4, closes=[100, 110, 121, 133.1])
    result = volatility(prices, 2)
    assert pytest.approx(result.loc[3, "volatility_2"], abs=1e-12) == 0


def test_max_drawdown_calculation() -> None:
    prices = _price_frame(["A"], periods=4, closes=[100, 120, 90, 110])
    result = max_drawdown(prices, 4)
    assert pytest.approx(result.loc[3, "max_drawdown_4"]) == -0.25


def test_liquidity_risk_flag() -> None:
    prices = _price_frame(["A"], periods=3, closes=[1, 2, 3], amounts=[10, 20, 30])
    result = liquidity_risk(prices, 2, amount_threshold=25)
    assert bool(result.loc[1, "low_liquidity_flag"]) is True
    assert bool(result.loc[2, "low_liquidity_flag"]) is False


def test_financial_factors_use_only_announced_data() -> None:
    financials = _financial_frame()
    latest = get_latest_available_financials(financials, "20260430")
    row = latest.loc[latest["ts_code"] == "A"].iloc[0]
    assert row["report_period"] == "2026Q1"


def test_future_financial_data_is_not_used() -> None:
    financials = _financial_frame()
    result = compute_fundamental_factors(financials, "20260430")
    row = result.loc[result["ts_code"] == "A"].iloc[0]
    assert row["roe"] == 10
    assert row["revenue_growth"] == 5


def test_pe_pb_ps_percentiles() -> None:
    daily_basic = pd.DataFrame(
        {
            "ts_code": ["A", "B", "C"],
            "trade_date": ["20260601"] * 3,
            "pe": [10, 20, 30],
            "pb": [1, 2, 3],
            "ps": [2, 4, 6],
            "dv_ratio": [1, 1, 1],
        }
    )
    result = compute_valuation_factors(daily_basic)
    row_a = result.loc[result["ts_code"] == "A"].iloc[0]
    assert row_a["pe_percentile"] == 100
    assert row_a["pb_percentile"] == 100
    assert row_a["ps_percentile"] == 100


def test_negative_pe_is_not_treated_as_cheap() -> None:
    daily_basic = pd.DataFrame(
        {
            "ts_code": ["A", "B", "C"],
            "trade_date": ["20260601"] * 3,
            "pe": [-5, 10, 20],
            "pb": [1, 2, 3],
            "ps": [1, 2, 3],
            "dv_ratio": [0, 0, 0],
        }
    )
    result = compute_valuation_factors(daily_basic)
    row_a = result.loc[result["ts_code"] == "A"].iloc[0]
    assert pd.isna(row_a["pe_percentile"])


def test_industry_percentile_calculation() -> None:
    daily_basic = pd.DataFrame(
        {
            "ts_code": ["A", "B", "C"],
            "trade_date": ["20260601"] * 3,
            "pe": [10, 20, 5],
            "pb": [1, 2, 3],
            "ps": [1, 2, 3],
            "dv_ratio": [0, 0, 0],
        }
    )
    stocks = pd.DataFrame({"ts_code": ["A", "B", "C"], "industry": ["Bank", "Bank", "Tech"]})
    result = compute_valuation_factors(daily_basic, stocks)
    row_a = result.loc[result["ts_code"] == "A"].iloc[0]
    row_c = result.loc[result["ts_code"] == "C"].iloc[0]
    assert row_a["industry_pe_percentile"] == 100
    assert row_c["industry_pe_percentile"] == 100


def test_missing_columns_raise_clear_error() -> None:
    with pytest.raises(ValueError, match="missing required columns"):
        moving_average(pd.DataFrame({"ts_code": ["A"]}), 3)


def test_empty_dataframe_is_safe() -> None:
    result = moving_average(pd.DataFrame(columns=["ts_code", "trade_date", "close"]), 3)
    assert result.empty
    assert "ma_3" in result.columns


def test_to_factor_long_output_format() -> None:
    wide = pd.DataFrame({"ts_code": ["A"], "trade_date": ["20260601"], "roe": [10], "pb": [1]})
    result = to_factor_long(wide, ["ts_code", "trade_date"], ["roe", "pb"])
    assert result.columns.tolist() == ["ts_code", "trade_date", "factor_name", "factor_value"]
    assert set(result["factor_name"]) == {"roe", "pb"}


def test_missing_factor_ratio() -> None:
    factors = pd.DataFrame(
        {
            "ts_code": ["A", "A", "A"],
            "trade_date": ["20260601"] * 3,
            "factor_name": ["roe", "pb", "ma20"],
            "factor_value": [1.0, None, None],
        }
    )
    result = missing_factor_ratio(factors)
    assert pytest.approx(result.loc[0, "missing_factor_ratio"]) == 2 / 3


def _price_frame(ts_codes: list[str], periods: int, closes: list[float], amounts: list[float] | None = None) -> pd.DataFrame:
    rows = []
    amounts = amounts or [1000.0 for _ in range(periods)]
    for ts_code in ts_codes:
        for index in range(periods):
            rows.append(
                {
                    "ts_code": ts_code,
                    "trade_date": f"202606{index + 1:02d}",
                    "close": closes[index],
                    "amount": amounts[index],
                }
            )
    return pd.DataFrame(rows)


def _financial_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts_code": ["A", "A", "B"],
            "report_period": ["2026Q1", "2026Q2", "2026Q1"],
            "announcement_date": ["20260420", "20260720", "20260425"],
            "roe": [10, 99, 8],
            "revenue_growth": [5, 99, 4],
            "profit_growth": [6, 99, 3],
            "gross_margin": [30, 99, 20],
            "net_margin": [10, 99, 8],
            "debt_to_assets": [40, 99, 50],
            "operating_cash_flow": [1000, 9999, 800],
            "goodwill": [0, 0, 0],
        }
    )
