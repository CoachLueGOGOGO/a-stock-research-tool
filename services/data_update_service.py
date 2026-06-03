from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from config.settings import get_settings
from data.akshare_adapter import AKShareAdapter
from data.data_cleaner import DataCleaner
from data.database import (
    create_tables,
    get_connection,
    insert_data_warnings,
    insert_update_log,
    upsert_dataframe,
)
from data.datasource_base import BaseDataSource
from data.sample_loader import SampleDataLoader
from data.tushare_adapter import TushareAdapter


TABLE_UPDATE_PLAN: dict[str, dict[str, Any]] = {
    "stocks": {"method": "get_stocks", "unique_keys": ["ts_code"], "uses_dates": False},
    "trade_calendar": {"method": "get_trade_calendar", "unique_keys": ["trade_date"], "uses_dates": False},
    "daily_prices": {"method": "get_daily_prices", "unique_keys": ["ts_code", "trade_date", "adj_type"], "uses_dates": True},
    "daily_basic": {"method": "get_daily_basic", "unique_keys": ["ts_code", "trade_date"], "uses_dates": True},
    "financial_indicators": {"method": "get_financial_indicators", "unique_keys": ["ts_code", "report_period"], "uses_dates": True},
    "benchmark_prices": {"method": "get_benchmark_prices", "unique_keys": ["benchmark_code", "trade_date"], "uses_dates": True},
}


@dataclass(frozen=True)
class DataUpdateService:
    database_path: Path | None = None
    sample_data_dir: Path | None = None

    def update(
        self,
        mode: str = "sample",
        start_date: str | None = None,
        end_date: str | None = None,
        tables: list[str] | None = None,
    ) -> dict[str, Any]:
        mode = mode.lower().strip()
        source = self._build_source(mode)
        selected_tables = tables or list(TABLE_UPDATE_PLAN.keys())
        unknown_tables = [table for table in selected_tables if table not in TABLE_UPDATE_PLAN]
        if unknown_tables:
            raise ValueError(f"Unsupported data update tables: {unknown_tables}")

        with get_connection(self.database_path) as connection:
            create_tables(connection)

        summary: dict[str, Any] = {
            "mode": mode,
            "status": "success",
            "tables": {},
        }
        cleaner = DataCleaner()
        for table_name in selected_tables:
            table_start = _now()
            rows_written = 0
            try:
                plan = TABLE_UPDATE_PLAN[table_name]
                raw_frame = self._fetch_table(source, plan["method"], bool(plan["uses_dates"]), start_date, end_date)
                cleaned_frame, warnings = cleaner.clean(table_name, raw_frame, plan["unique_keys"])
                rows_written = upsert_dataframe(table_name, cleaned_frame, plan["unique_keys"], self.database_path)
                warning_count = insert_data_warnings(warnings, self.database_path, source=source.source_name)
                insert_update_log(
                    task_name=f"update_{table_name}",
                    source=source.source_name,
                    status="success",
                    message=f"Updated {table_name}",
                    rows_affected=rows_written,
                    start_time=table_start,
                    database_path=self.database_path,
                )
                summary["tables"][table_name] = {"rows": rows_written, "warnings": warning_count}
            except Exception as exc:
                insert_update_log(
                    task_name=f"update_{table_name}",
                    source=getattr(source, "source_name", mode),
                    status="failed",
                    message=str(exc),
                    rows_affected=rows_written,
                    start_time=table_start,
                    database_path=self.database_path,
                )
                summary["status"] = "failed"
                summary["tables"][table_name] = {"rows": rows_written, "warnings": 0, "error": str(exc)}
                raise
        return summary

    def get_database_status(self) -> dict[str, Any]:
        tables = [
            "stocks",
            "daily_prices",
            "daily_basic",
            "financial_indicators",
            "benchmark_prices",
            "data_warnings",
            "data_update_logs",
        ]
        status: dict[str, Any] = {"tables": {}, "latest_update_time": None}
        with get_connection(self.database_path) as connection:
            for table in tables:
                try:
                    row = connection.execute(f'SELECT COUNT(*) AS row_count FROM "{table}"').fetchone()
                    status["tables"][table] = int(row["row_count"])
                except Exception:
                    status["tables"][table] = 0
            latest = connection.execute("SELECT MAX(end_time) AS latest FROM data_update_logs").fetchone()
            status["latest_update_time"] = latest["latest"] if latest else None
            status["recent_warnings"] = pd.read_sql_query(
                "SELECT table_name, ts_code, trade_date, warning_type, message FROM data_warnings ORDER BY id DESC LIMIT 20",
                connection,
            )
            status["recent_logs"] = pd.read_sql_query(
                "SELECT task_name, source, start_time, end_time, status, message, rows_affected FROM data_update_logs ORDER BY id DESC LIMIT 20",
                connection,
            )
        return status

    def _build_source(self, mode: str) -> BaseDataSource:
        settings = get_settings()
        if mode == "sample":
            sample_dir = self.sample_data_dir or settings.project_root / "sample_data"
            return SampleDataLoader(sample_dir)
        if mode == "tushare":
            return TushareAdapter()
        if mode == "akshare":
            return AKShareAdapter()
        raise ValueError(f"Unsupported data update mode: {mode}")

    @staticmethod
    def _fetch_table(
        source: BaseDataSource,
        method_name: str,
        uses_dates: bool,
        start_date: str | None,
        end_date: str | None,
    ) -> pd.DataFrame:
        method = getattr(source, method_name)
        if uses_dates:
            return method(start_date, end_date)
        return method()


def _now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat()
