from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd


TABLE_REQUIRED_COLUMNS: dict[str, list[str]] = {
    "stocks": ["ts_code", "symbol", "name", "exchange", "list_date", "industry", "market", "is_st", "status", "updated_at"],
    "trade_calendar": ["trade_date", "is_open", "updated_at"],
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
    "benchmark_prices": ["benchmark_code", "trade_date", "close", "source", "updated_at"],
}

DATE_COLUMNS = {"trade_date", "list_date", "announcement_date"}
PRICE_COLUMNS = {"open", "high", "low", "close", "pre_close"}
NON_NEGATIVE_COLUMNS = {"volume", "amount"}


@dataclass(frozen=True)
class DataWarning:
    table: str
    warning_type: str
    message: str
    ts_code: str | None = None
    trade_date: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "table": self.table,
            "ts_code": self.ts_code,
            "trade_date": self.trade_date,
            "warning_type": self.warning_type,
            "message": self.message,
        }


class DataCleaner:
    def clean(
        self,
        table_name: str,
        frame: pd.DataFrame,
        unique_keys: list[str],
    ) -> tuple[pd.DataFrame, list[dict[str, Any]]]:
        if frame is None:
            raise ValueError(f"{table_name}: input DataFrame is None")
        if frame.empty:
            raise ValueError(f"{table_name}: input DataFrame is empty")

        required = TABLE_REQUIRED_COLUMNS.get(table_name)
        if required is None:
            raise ValueError(f"Unsupported table for cleaning: {table_name}")
        ensure_columns(frame, required, table_name)
        ensure_columns(frame, unique_keys, f"{table_name} unique keys")

        cleaned = frame.copy()
        cleaned = self._standardize_dates(cleaned)
        warnings: list[DataWarning] = []
        warnings.extend(self._check_null_ratios(table_name, cleaned))
        warnings.extend(self._check_duplicate_keys(table_name, cleaned, unique_keys))
        warnings.extend(self._check_negative_values(table_name, cleaned))

        cleaned = cleaned.drop_duplicates(subset=unique_keys, keep="last").reset_index(drop=True)
        return cleaned, [warning.to_dict() for warning in warnings]

    @staticmethod
    def _standardize_dates(frame: pd.DataFrame) -> pd.DataFrame:
        result = frame.copy()
        for column in DATE_COLUMNS.intersection(result.columns):
            result[column] = result[column].map(_normalize_date)
        return result

    @staticmethod
    def _check_null_ratios(table_name: str, frame: pd.DataFrame) -> list[DataWarning]:
        warnings: list[DataWarning] = []
        for column in frame.columns:
            null_ratio = _empty_mask(frame[column]).mean()
            if null_ratio > 0:
                warnings.append(
                    DataWarning(
                        table=table_name,
                        warning_type="missing_values",
                        message=f"Column {column} has missing ratio {null_ratio:.2%}.",
                    )
                )
        return warnings

    @staticmethod
    def _check_duplicate_keys(table_name: str, frame: pd.DataFrame, unique_keys: list[str]) -> list[DataWarning]:
        duplicated = frame.duplicated(subset=unique_keys, keep=False)
        if not duplicated.any():
            return []
        count = int(duplicated.sum())
        return [
            DataWarning(
                table=table_name,
                warning_type="duplicate_keys",
                message=f"Found {count} rows with duplicate unique keys {unique_keys}; keeping the last row.",
            )
        ]

    @staticmethod
    def _check_negative_values(table_name: str, frame: pd.DataFrame) -> list[DataWarning]:
        warnings: list[DataWarning] = []
        for column in PRICE_COLUMNS.intersection(frame.columns):
            numeric = pd.to_numeric(frame[column], errors="coerce")
            for index in numeric[numeric < 0].index:
                warnings.append(_row_warning(table_name, frame, index, "negative_price", f"{column} is negative."))
        for column in NON_NEGATIVE_COLUMNS.intersection(frame.columns):
            numeric = pd.to_numeric(frame[column], errors="coerce")
            for index in numeric[numeric < 0].index:
                warnings.append(_row_warning(table_name, frame, index, "negative_volume_or_amount", f"{column} is negative."))
        return warnings


def ensure_columns(frame: pd.DataFrame, required_columns: list[str], dataset_name: str) -> None:
    missing = [column for column in required_columns if column not in frame.columns]
    if missing:
        raise ValueError(f"{dataset_name} is missing required columns: {missing}")


def add_source_and_updated_at(frame: pd.DataFrame, source: str, updated_at: str) -> pd.DataFrame:
    result = frame.copy()
    result["source"] = source
    result["updated_at"] = updated_at
    return result


def _normalize_date(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    if not text:
        return None
    digits = text.replace("-", "").replace("/", "")
    if len(digits) >= 8 and digits[:8].isdigit():
        return digits[:8]
    return text


def _empty_mask(series: pd.Series) -> pd.Series:
    return series.isna() | (series.astype(str).str.strip() == "")


def _row_warning(table_name: str, frame: pd.DataFrame, index: int, warning_type: str, message: str) -> DataWarning:
    row = frame.loc[index]
    return DataWarning(
        table=table_name,
        ts_code=str(row.get("ts_code")) if "ts_code" in frame.columns else None,
        trade_date=str(row.get("trade_date")) if "trade_date" in frame.columns else None,
        warning_type=warning_type,
        message=message,
    )
