from __future__ import annotations

from pathlib import Path

import pandas as pd

from data.datasource_base import BaseDataSource, DataSourceError


SAMPLE_REQUIRED_COLUMNS: dict[str, list[str]] = {
    "stocks": [
        "ts_code",
        "symbol",
        "name",
        "exchange",
        "list_date",
        "industry",
        "market",
        "is_st",
        "status",
        "updated_at",
    ],
    "daily_prices": [
        "ts_code",
        "trade_date",
        "open",
        "high",
        "low",
        "close",
        "pre_close",
        "volume",
        "amount",
        "adj_type",
        "source",
        "updated_at",
    ],
    "daily_basic": [
        "ts_code",
        "trade_date",
        "total_mv",
        "circ_mv",
        "turnover_rate",
        "pe",
        "pb",
        "ps",
        "dv_ratio",
        "source",
        "updated_at",
    ],
    "financial_indicators": [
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
        "source",
        "updated_at",
    ],
    "benchmark_prices": [
        "benchmark_code",
        "trade_date",
        "close",
        "source",
        "updated_at",
    ],
}


class SampleDataLoader(BaseDataSource):
    source_name = "sample"

    def __init__(self, sample_data_dir: Path) -> None:
        self.sample_data_dir = sample_data_dir

    def get_stocks(self) -> pd.DataFrame:
        return self._read_csv("stocks")

    def get_trade_calendar(self) -> pd.DataFrame:
        calendar_path = self.sample_data_dir / "trade_calendar.csv"
        if calendar_path.exists():
            return self._read_csv("trade_calendar", required_columns=["trade_date", "is_open", "updated_at"])
        daily_prices = self.get_daily_prices(None, None)
        if daily_prices.empty:
            raise DataSourceError("Cannot derive trade_calendar because sample daily_prices.csv is empty.")
        dates = sorted(daily_prices["trade_date"].dropna().astype(str).unique().tolist())
        return pd.DataFrame(
            {
                "trade_date": dates,
                "is_open": [1 for _ in dates],
                "updated_at": ["2026-06-02T00:00:00" for _ in dates],
            }
        )

    def get_daily_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        return self._filter_by_date(self._read_csv("daily_prices"), start_date, end_date)

    def get_daily_basic(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        return self._filter_by_date(self._read_csv("daily_basic"), start_date, end_date)

    def get_financial_indicators(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        frame = self._read_csv("financial_indicators")
        return self._filter_by_date(frame, start_date, end_date, date_column="announcement_date")

    def get_benchmark_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        return self._filter_by_date(self._read_csv("benchmark_prices"), start_date, end_date)

    def _read_csv(self, table_name: str, required_columns: list[str] | None = None) -> pd.DataFrame:
        path = self.sample_data_dir / f"{table_name}.csv"
        if not path.exists():
            raise DataSourceError(f"Sample data file not found: {path}")
        try:
            frame = pd.read_csv(path, dtype=str, keep_default_na=False)
        except pd.errors.EmptyDataError as exc:
            raise DataSourceError(f"Sample data file is empty: {path}") from exc
        except Exception as exc:
            raise DataSourceError(f"Failed to read sample data file {path}: {exc}") from exc
        if frame.empty:
            raise DataSourceError(f"Sample data file has no rows: {path}")

        expected = required_columns or SAMPLE_REQUIRED_COLUMNS.get(table_name)
        if expected:
            missing = [column for column in expected if column not in frame.columns]
            if missing:
                raise DataSourceError(f"Sample data file {path} is missing required columns: {missing}")
        return frame

    @staticmethod
    def _filter_by_date(
        frame: pd.DataFrame,
        start_date: str | None,
        end_date: str | None,
        date_column: str = "trade_date",
    ) -> pd.DataFrame:
        if date_column not in frame.columns:
            return frame
        result = frame.copy()
        normalized = result[date_column].astype(str).str.replace("-", "", regex=False)
        if start_date:
            result = result.loc[normalized >= str(start_date).replace("-", "")]
            normalized = result[date_column].astype(str).str.replace("-", "", regex=False)
        if end_date:
            result = result.loc[normalized <= str(end_date).replace("-", "")]
        return result.reset_index(drop=True)
