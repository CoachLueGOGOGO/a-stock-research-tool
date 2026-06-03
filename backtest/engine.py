from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Any

import pandas as pd

from backtest.execution import ExecutionModel
from backtest.metrics import annual_return, cumulative_return, max_drawdown, monthly_returns, sharpe_ratio, turnover, win_rate
from backtest.portfolio import Portfolio
from backtest.trading_calendar import TradingCalendar
from data.database import read_table
from services.screening_service import ScreeningService


@dataclass(frozen=True)
class BacktestEngine:
    database_path: Any = None
    screening_service: ScreeningService | None = None

    def run(
        self,
        start_date: str,
        end_date: str,
        initial_cash: float,
        top_n: int,
        config: dict,
        benchmark: str = "000300.SH",
    ) -> dict[str, Any]:
        backtest_id = str(uuid.uuid4())
        tables = self._load_tables()
        calendar = TradingCalendar(tables["trade_calendar"])
        rebalance_dates = calendar.get_month_end_trading_dates(start_date, end_date)
        if not rebalance_dates:
            raise RuntimeError("No rebalance dates found in the requested period.")
        prices = tables["daily_prices"].copy()
        prices["trade_date"] = prices["trade_date"].astype(str).str.replace("-", "", regex=False)
        portfolio = Portfolio(backtest_id=backtest_id, initial_cash=initial_cash)
        execution = ExecutionModel()
        cost_config = config.get("backtest", {})
        service = self.screening_service or ScreeningService(database_path=self.database_path)
        equity_rows = []

        for signal_date in rebalance_dates:
            try:
                execution_date = calendar.get_next_trading_date(signal_date)
            except ValueError:
                continue
            if execution_date > str(end_date).replace("-", "")[:8]:
                continue
            try:
                screening = service.run(signal_date, top_n=top_n, strategy_config=config)
            except RuntimeError:
                continue
            selected = screening["results"].loc[screening["results"]["selected"], "ts_code"].astype(str).head(top_n).tolist()
            target_weights = portfolio.target_equal_weights(selected)
            portfolio.rebalance(execution_date, target_weights, prices, execution, cost_config)
            equity_rows.append(
                {
                    "trade_date": execution_date,
                    "equity": portfolio.total_asset(execution_date, prices),
                    "cash": portfolio.cash,
                }
            )
        if not equity_rows:
            raise RuntimeError("Backtest produced no equity records; check date range and sample data.")
        equity_curve = pd.DataFrame(equity_rows).drop_duplicates("trade_date").sort_values("trade_date").reset_index(drop=True)
        trades = pd.DataFrame(portfolio.trades)
        positions = pd.DataFrame(portfolio.position_snapshots)
        returns = equity_curve["equity"].pct_change().dropna()
        metrics = {
            "cumulative_return": cumulative_return(equity_curve["equity"]),
            "annual_return": annual_return(equity_curve["equity"]),
            "max_drawdown": max_drawdown(equity_curve["equity"]),
            "sharpe": sharpe_ratio(returns),
            "win_rate": win_rate(returns),
            "turnover": turnover(trades, equity_curve["equity"]),
        }
        benchmark_curve = self._benchmark_curve(tables["benchmark_prices"], benchmark, equity_curve["trade_date"].tolist())
        return {
            "backtest_id": backtest_id,
            "status": "success",
            "start_date": str(start_date).replace("-", "")[:8],
            "end_date": str(end_date).replace("-", "")[:8],
            "metrics": metrics,
            "trades": trades,
            "positions": positions,
            "equity_curve": equity_curve,
            "monthly_returns": monthly_returns(equity_curve),
            "benchmark_curve": benchmark_curve,
        }

    def _load_tables(self) -> dict[str, pd.DataFrame]:
        return {
            "trade_calendar": read_table("trade_calendar", self.database_path),
            "daily_prices": read_table("daily_prices", self.database_path),
            "benchmark_prices": read_table("benchmark_prices", self.database_path),
        }

    @staticmethod
    def _benchmark_curve(benchmark_prices: pd.DataFrame, benchmark: str, dates: list[str]) -> pd.DataFrame:
        if benchmark_prices.empty:
            return pd.DataFrame(columns=["trade_date", "benchmark_value"])
        data = benchmark_prices.copy()
        data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
        data = data.loc[(data["benchmark_code"] == benchmark) & (data["trade_date"].isin(dates))].sort_values("trade_date")
        if data.empty:
            return pd.DataFrame(columns=["trade_date", "benchmark_value"])
        first = float(data.iloc[0]["close"])
        data["benchmark_value"] = pd.to_numeric(data["close"], errors="coerce") / first
        return data[["trade_date", "benchmark_value"]].reset_index(drop=True)
