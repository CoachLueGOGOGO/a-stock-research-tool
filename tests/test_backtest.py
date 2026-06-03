from __future__ import annotations

import pandas as pd
import pytest

from backtest.execution import ExecutionModel
from backtest.metrics import annual_return, max_drawdown, sharpe_ratio
from backtest.portfolio import Portfolio
from backtest.trading_calendar import TradingCalendar
from data.database import initialize_database, read_table
from services.backtest_service import BacktestService
from services.data_update_service import DataUpdateService


def test_month_end_trading_dates() -> None:
    cal = TradingCalendar(_calendar())
    assert cal.get_month_end_trading_dates("20240101", "20240228") == ["20240131", "20240228"]


def test_next_trading_date() -> None:
    cal = TradingCalendar(_calendar())
    assert cal.get_next_trading_date("20240131") == "20240201"
    with pytest.raises(ValueError):
        cal.get_next_trading_date("20240228")


def test_suspended_cannot_buy() -> None:
    model = ExecutionModel()
    assert not model.can_buy("A", "20240102", _prices(is_suspended=1)).can_trade


def test_missing_open_cannot_buy() -> None:
    model = ExecutionModel()
    assert not model.can_buy("A", "20240102", _prices(open_price=None)).can_trade


def test_buy_fee() -> None:
    costs = ExecutionModel().calculate_transaction_cost(1000, "buy", {"buy_fee": 0.001})
    assert costs["fee"] == 1
    assert costs["tax"] == 0


def test_sell_fee_and_tax() -> None:
    costs = ExecutionModel().calculate_transaction_cost(1000, "sell", {"sell_fee": 0.001, "stamp_tax": 0.002})
    assert costs["fee"] == 1
    assert costs["tax"] == 2


def test_slippage_changes_price() -> None:
    model = ExecutionModel()
    prices = _prices(open_price=10)
    assert model.get_execution_price("A", "20240102", prices, "buy", {"slippage": 0.01}) == 10.1
    assert model.get_execution_price("A", "20240102", prices, "sell", {"slippage": 0.01}) == 9.9


def test_equal_weight_target() -> None:
    portfolio = Portfolio("bt")
    assert portfolio.target_equal_weights(["A", "B"]) == {"A": 0.5, "B": 0.5}


def test_cash_shortage_does_not_make_negative_cash() -> None:
    portfolio = Portfolio("bt", initial_cash=100)
    portfolio.rebalance(
        "20240102",
        {"A": 1.0},
        _prices(open_price=1000),
        ExecutionModel(),
        {"buy_fee": 0.001, "sell_fee": 0.001, "stamp_tax": 0.001, "slippage": 0.0},
    )
    assert portfolio.cash >= 0


def test_max_drawdown_metric() -> None:
    assert max_drawdown(pd.Series([1.0, 1.2, 0.9, 1.1])) == -0.25


def test_annual_return_stable() -> None:
    assert annual_return(pd.Series([1.0])) == 0


def test_sharpe_stable() -> None:
    assert sharpe_ratio(pd.Series([0.0, 0.0])) == 0


def test_backtest_engine_runs_with_sample_data(tmp_path) -> None:
    db_path = _sample_db(tmp_path)
    result = BacktestService(database_path=db_path).run("20231001", "20240131", top_n=2)
    assert result["status"] == "success"
    assert not result["equity_curve"].empty


def test_backtest_writes_results_trades_positions(tmp_path) -> None:
    db_path = _sample_db(tmp_path)
    result = BacktestService(database_path=db_path).run("20231001", "20240131", top_n=2)
    assert result["backtest_id"] in read_table("backtest_results", db_path)["backtest_id"].tolist()
    assert not read_table("backtest_trades", db_path).empty
    assert not read_table("backtest_positions", db_path).empty


def test_backtest_financial_visibility_no_future_data(tmp_path) -> None:
    db_path = _sample_db(tmp_path)
    result = BacktestService(database_path=db_path).run("20231001", "20240131", top_n=2)
    runs = read_table("strategy_runs", db_path)
    assert (runs["trade_date"].astype(str) <= "20240131").all()
    assert not result["trades"].empty


def test_no_tushare_token_does_not_affect_backtest(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("TUSHARE_TOKEN", raising=False)
    db_path = _sample_db(tmp_path)
    result = BacktestService(database_path=db_path).run("20231001", "20240131", top_n=2)
    assert result["status"] == "success"


def _calendar() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "trade_date": ["20240130", "20240131", "20240201", "20240228"],
            "is_open": [1, 1, 1, 1],
        }
    )


def _prices(open_price=10, is_suspended=0) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts_code": ["A"],
            "trade_date": ["20240102"],
            "open": [open_price],
            "close": [10],
            "is_suspended": [is_suspended],
        }
    )


def _sample_db(tmp_path):
    db_path = tmp_path / "bt.db"
    initialize_database(db_path)
    DataUpdateService(database_path=db_path).update(mode="sample")
    return db_path
