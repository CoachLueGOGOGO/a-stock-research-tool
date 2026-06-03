from __future__ import annotations

from pathlib import Path

import pytest

from data.database import initialize_database
from services.backtest_service import BacktestService
from services.data_update_service import DataUpdateService
from services.screening_service import ScreeningService
from services.stock_detail_service import StockDetailService


BANNED = ["买入", "卖出", "推荐", "强烈推荐", "目标价", "稳赚", "必涨", "确定性机会"]
PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_ui_app_can_import() -> None:
    import ui.app  # noqa: F401


def test_page_modules_can_import() -> None:
    import ui.pages.backtest_page  # noqa: F401
    import ui.pages.data_management_page  # noqa: F401
    import ui.pages.screener_page  # noqa: F401
    import ui.pages.stock_detail_page  # noqa: F401


def test_ui_page_sources_do_not_contain_banned_words() -> None:
    files = [
        PROJECT_ROOT / "ui" / "app.py",
        PROJECT_ROOT / "ui" / "pages" / "data_management_page.py",
        PROJECT_ROOT / "ui" / "pages" / "screener_page.py",
        PROJECT_ROOT / "ui" / "pages" / "stock_detail_page.py",
        PROJECT_ROOT / "ui" / "pages" / "backtest_page.py",
    ]
    combined = "\n".join(path.read_text(encoding="utf-8") for path in files)
    found = [word for word in BANNED if word in combined]
    assert found == []


def test_stock_detail_service_missing_stock_returns_clear_status(tmp_path) -> None:
    db_path = tmp_path / "empty.db"
    initialize_database(db_path)
    result = StockDetailService(database_path=db_path).get_stock_detail("NOPE")
    assert result["status"] == "not_found"
    assert "message" in result


def test_empty_database_status_is_clear(tmp_path) -> None:
    db_path = tmp_path / "empty.db"
    initialize_database(db_path)
    status = DataUpdateService(database_path=db_path).get_database_status()
    assert status["tables"]["stocks"] == 0


def test_sample_screener_service_still_runs(tmp_path) -> None:
    db_path = _sample_db(tmp_path)
    result = ScreeningService(database_path=db_path).run("20240131", top_n=2)
    assert result["status"] == "success"


def test_sample_backtest_service_still_runs(tmp_path) -> None:
    db_path = _sample_db(tmp_path)
    result = BacktestService(database_path=db_path).run("20231001", "20240131", top_n=2)
    assert result["status"] == "success"


def _sample_db(tmp_path):
    db_path = tmp_path / "sample.db"
    initialize_database(db_path)
    DataUpdateService(database_path=db_path).update(mode="sample")
    return db_path
