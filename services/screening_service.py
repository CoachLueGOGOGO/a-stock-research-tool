from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from config.settings import load_strategy_config
from data.database import get_connection, read_table, upsert_dataframe
from explanation.explanation_generator import ExplanationGenerator
from factor.common import to_factor_long
from factor.fundamental_factors import FUNDAMENTAL_FACTOR_COLUMNS, compute_fundamental_factors
from factor.risk_factors import RISK_FACTOR_COLUMNS, compute_risk_factors
from factor.technical_factors import TECHNICAL_FACTOR_COLUMNS, compute_technical_factors
from factor.valuation_factors import VALUATION_FACTOR_COLUMNS, compute_valuation_factors
from screener.stock_pool import StockPoolBuilder
from scoring.scorer import ScoreCalculator


@dataclass(frozen=True)
class ScreeningService:
    database_path: Path | None = None

    def run(self, trade_date: str, top_n: int = 20, strategy_config: dict | None = None) -> dict[str, Any]:
        """Run stock-pool filtering and scoring for a given trade_date."""
        config = strategy_config or load_strategy_config()
        trade_date = str(trade_date).replace("-", "")[:8]
        tables = self._load_tables()
        self._ensure_data_available(tables)

        pool = StockPoolBuilder(config.get("stock_pool", {})).build(
            tables["stocks"],
            tables["daily_prices"],
            tables["daily_basic"],
            trade_date,
        )
        eligible_codes = pool["eligible"]["ts_code"].astype(str).tolist()
        if not eligible_codes:
            raise RuntimeError(f"No eligible stocks for trade_date={trade_date}. Excluded summary: {pool['summary']}")

        factor_values = self._compute_factor_values(tables, trade_date, config)
        factor_values = factor_values.loc[factor_values["ts_code"].isin(eligible_codes)].copy()
        if factor_values.empty:
            raise RuntimeError(f"No factor values available for eligible stocks on trade_date={trade_date}.")

        score_calculator = ScoreCalculator(
            factor_weights=config.get("factor_weights", {}),
            category_weights=config.get("scoring_weights", {}),
            max_missing_factor_ratio=float(config.get("risk_control", {}).get("max_missing_factor_ratio", 0.30)),
        )
        scores = score_calculator.calculate(factor_values)
        scores = scores.sort_values(["selected", "total_score"], ascending=[False, False], na_position="last").reset_index(drop=True)
        scores["selected"] = scores["selected"].astype(bool)
        selected = scores.loc[scores["selected"]].head(top_n).copy()
        selected_codes = set(selected["ts_code"].astype(str))
        scores["selected"] = scores["ts_code"].astype(str).isin(selected_codes)
        scores = ExplanationGenerator().generate_batch(scores, factor_values, config)
        scores = self._attach_stock_names(scores, tables["stocks"])
        run_id = str(uuid.uuid4())
        self._save_run(run_id, trade_date, config)
        self._save_results(run_id, trade_date, scores, selected_codes=selected_codes)
        return {
            "run_id": run_id,
            "trade_date": trade_date,
            "status": "success",
            "eligible_count": len(eligible_codes),
            "selected_count": len(selected),
            "results": scores,
            "excluded_summary": pool["summary"],
        }

    def _load_tables(self) -> dict[str, pd.DataFrame]:
        return {
            "stocks": read_table("stocks", self.database_path),
            "daily_prices": read_table("daily_prices", self.database_path),
            "daily_basic": read_table("daily_basic", self.database_path),
            "financial_indicators": read_table("financial_indicators", self.database_path),
            "benchmark_prices": read_table("benchmark_prices", self.database_path),
        }

    @staticmethod
    def _ensure_data_available(tables: dict[str, pd.DataFrame]) -> None:
        empty = [name for name, frame in tables.items() if frame.empty and name != "benchmark_prices"]
        if empty:
            raise RuntimeError(f"Database tables are empty: {empty}. Run scripts/update_data.py --mode sample first.")

    @staticmethod
    def _compute_factor_values(tables: dict[str, pd.DataFrame], trade_date: str, config: dict) -> pd.DataFrame:
        prices = tables["daily_prices"].copy()
        basics = tables["daily_basic"].copy()
        benchmark = tables["benchmark_prices"].copy()
        prices["trade_date"] = prices["trade_date"].astype(str).str.replace("-", "", regex=False)
        basics["trade_date"] = basics["trade_date"].astype(str).str.replace("-", "", regex=False)
        benchmark["trade_date"] = benchmark["trade_date"].astype(str).str.replace("-", "", regex=False)
        price_history = prices.loc[prices["trade_date"] <= trade_date].copy()
        basic_day = basics.loc[basics["trade_date"] == trade_date].copy()
        if basic_day.empty:
            latest_dates = basics.loc[basics["trade_date"] <= trade_date].groupby("ts_code")["trade_date"].transform("max")
            basic_day = basics.loc[(basics["trade_date"] <= trade_date) & (basics["trade_date"] == latest_dates)].copy()
            basic_day["trade_date"] = trade_date
        benchmark_history = benchmark.loc[benchmark["trade_date"] <= trade_date].copy()
        if "benchmark_code" in benchmark_history.columns:
            benchmark_history = benchmark_history.loc[benchmark_history["benchmark_code"] == "000300.SH"].copy()

        fundamental = compute_fundamental_factors(tables["financial_indicators"], trade_date)
        valuation = compute_valuation_factors(basic_day, tables["stocks"])
        technical = compute_technical_factors(price_history, benchmark_history)
        technical = technical.loc[technical["trade_date"] == trade_date].copy()
        risk = compute_risk_factors(
            price_history,
            factor_df=None,
            config={"amount_threshold": config.get("stock_pool", {}).get("min_avg_amount_20d", 0)},
        )
        risk = risk.loc[risk["trade_date"] == trade_date].copy()
        first_pass = pd.concat(
            [
                to_factor_long(fundamental, ["ts_code", "trade_date"], FUNDAMENTAL_FACTOR_COLUMNS),
                to_factor_long(valuation, ["ts_code", "trade_date"], VALUATION_FACTOR_COLUMNS),
                to_factor_long(technical, ["ts_code", "trade_date"], TECHNICAL_FACTOR_COLUMNS),
            ],
            ignore_index=True,
        )
        missing = compute_risk_factors(
            price_history,
            factor_df=first_pass,
            config={"amount_threshold": config.get("stock_pool", {}).get("min_avg_amount_20d", 0)},
        )
        missing = missing.loc[missing["trade_date"] == trade_date, ["ts_code", "trade_date", "missing_factor_ratio"]]
        risk = risk.drop(columns=["missing_factor_ratio"], errors="ignore").merge(missing, on=["ts_code", "trade_date"], how="left")
        return pd.concat(
            [
                first_pass,
                to_factor_long(risk, ["ts_code", "trade_date"], RISK_FACTOR_COLUMNS),
            ],
            ignore_index=True,
        )

    def _save_run(self, run_id: str, trade_date: str, config: dict) -> None:
        frame = pd.DataFrame(
            [
                {
                    "run_id": run_id,
                    "trade_date": trade_date,
                    "strategy_name": "default",
                    "config_json": json.dumps(config, ensure_ascii=False),
                    "created_at": _now(),
                }
            ]
        )
        upsert_dataframe("strategy_runs", frame, ["run_id"], self.database_path)

    def _save_results(self, run_id: str, trade_date: str, scores: pd.DataFrame, selected_codes: set[str]) -> None:
        now = _now()
        rows = []
        for _, row in scores.iterrows():
            ts_code = str(row["ts_code"])
            rows.append(
                {
                    "run_id": run_id,
                    "trade_date": trade_date,
                    "ts_code": ts_code,
                    "total_score": row.get("total_score"),
                    "fundamental_score": row.get("fundamental_score"),
                    "valuation_score": row.get("valuation_score"),
                    "trend_score": row.get("trend_score"),
                    "risk_score": row.get("risk_score"),
                    "selected": 1 if ts_code in selected_codes else 0,
                    "reason_json": row.get("reason_json"),
                    "risk_json": row.get("risk_json"),
                    "created_at": now,
                }
            )
        frame = pd.DataFrame(rows)
        with get_connection(self.database_path) as connection:
            frame.to_sql("screening_results", connection, if_exists="append", index=False)

    @staticmethod
    def _attach_stock_names(scores: pd.DataFrame, stocks: pd.DataFrame) -> pd.DataFrame:
        if stocks.empty or "name" not in stocks.columns:
            return scores
        merged = scores.merge(stocks[["ts_code", "name"]], on="ts_code", how="left")
        columns = ["ts_code", "name", *[column for column in merged.columns if column not in {"ts_code", "name"}]]
        return merged[columns]


def _now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat()
