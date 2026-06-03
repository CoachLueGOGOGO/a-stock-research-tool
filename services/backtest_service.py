from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from backtest.engine import BacktestEngine
from config.settings import load_strategy_config
from data.database import insert_backtest_positions, insert_backtest_result, insert_backtest_trades


@dataclass(frozen=True)
class BacktestService:
    database_path: Path | None = None

    def run(
        self,
        start_date: str,
        end_date: str,
        top_n: int = 20,
        initial_cash: float = 1_000_000.0,
        benchmark: str = "000300.SH",
        strategy_config: dict | None = None,
    ) -> dict[str, Any]:
        config = strategy_config or load_strategy_config()
        result = BacktestEngine(database_path=self.database_path).run(start_date, end_date, initial_cash, top_n, config, benchmark)
        metrics = result["metrics"]
        insert_backtest_result(
            {
                "backtest_id": result["backtest_id"],
                "strategy_name": "default",
                "start_date": result["start_date"],
                "end_date": result["end_date"],
                "annual_return": metrics["annual_return"],
                "max_drawdown": metrics["max_drawdown"],
                "sharpe": metrics["sharpe"],
                "win_rate": metrics["win_rate"],
                "turnover": metrics["turnover"],
                "benchmark": benchmark,
                "created_at": datetime.utcnow().replace(microsecond=0).isoformat(),
            },
            self.database_path,
        )
        insert_backtest_trades(result["trades"], self.database_path)
        insert_backtest_positions(result["positions"], self.database_path)
        return result
