from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from data.data_cleaner import DataCleaner
from data.database import initialize_database, read_table
from data.datasource_base import DataSourceError
from data.sample_loader import SampleDataLoader
from data.tushare_adapter import TushareAdapter
from services.data_update_service import DataUpdateService


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_ROOT / "sample_data"


def test_sample_data_can_be_read() -> None:
    loader = SampleDataLoader(SAMPLE_DIR)
    stocks = loader.get_stocks()
    prices = loader.get_daily_prices(None, None)
    calendar = loader.get_trade_calendar()

    assert not stocks.empty
    assert not prices.empty
    assert not calendar.empty
    assert "ts_code" in stocks.columns


def test_database_can_initialize(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    initialized = initialize_database(db_path)
    assert initialized.exists()


def test_sample_data_can_write_to_database(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    service = DataUpdateService(database_path=db_path, sample_data_dir=SAMPLE_DIR)
    summary = service.update(mode="sample")

    assert summary["status"] == "success"
    assert summary["tables"]["stocks"]["rows"] > 0
    assert len(read_table("stocks", db_path)) == 6
    assert len(read_table("daily_prices", db_path)) > 100


def test_repeat_sample_import_does_not_duplicate_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    service = DataUpdateService(database_path=db_path, sample_data_dir=SAMPLE_DIR)
    service.update(mode="sample")
    first_counts = {
        "stocks": len(read_table("stocks", db_path)),
        "daily_prices": len(read_table("daily_prices", db_path)),
        "benchmark_prices": len(read_table("benchmark_prices", db_path)),
    }
    service.update(mode="sample")

    assert len(read_table("stocks", db_path)) == first_counts["stocks"]
    assert len(read_table("daily_prices", db_path)) == first_counts["daily_prices"]
    assert len(read_table("benchmark_prices", db_path)) == first_counts["benchmark_prices"]


def test_missing_required_field_raises_clear_error(tmp_path: Path) -> None:
    sample_dir = tmp_path / "sample_data"
    sample_dir.mkdir()
    (sample_dir / "stocks.csv").write_text("ts_code,name\n000001.SZ,平安银行\n", encoding="utf-8")

    loader = SampleDataLoader(sample_dir)
    with pytest.raises(DataSourceError, match="missing required columns"):
        loader.get_stocks()


def test_negative_price_generates_warning() -> None:
    frame = pd.DataFrame(
        {
            "ts_code": ["000001.SZ"],
            "trade_date": ["2026-06-01"],
            "open": ["-1"],
            "high": ["10"],
            "low": ["9"],
            "close": ["10"],
            "pre_close": ["9.8"],
            "volume": ["100"],
            "amount": ["1000"],
            "adj_type": ["qfq"],
            "source": ["test"],
            "updated_at": ["2026-06-02T00:00:00"],
        }
    )

    _, warnings = DataCleaner().clean("daily_prices", frame, ["ts_code", "trade_date", "adj_type"])
    assert any(warning["warning_type"] == "negative_price" for warning in warnings)


def test_update_logs_and_warnings_are_written(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    service = DataUpdateService(database_path=db_path, sample_data_dir=SAMPLE_DIR)
    service.update(mode="sample")

    logs = read_table("data_update_logs", db_path)
    warnings = read_table("data_warnings", db_path)
    assert len(logs) >= 6
    assert len(warnings) >= 1
    assert "financial_indicators" in set(warnings["table_name"])


def test_missing_tushare_token_does_not_affect_sample_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TUSHARE_TOKEN", raising=False)
    db_path = tmp_path / "test.db"

    service = DataUpdateService(database_path=db_path, sample_data_dir=SAMPLE_DIR)
    summary = service.update(mode="sample")

    assert summary["status"] == "success"
    with pytest.raises(DataSourceError, match="TUSHARE_TOKEN"):
        TushareAdapter()
