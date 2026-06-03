from __future__ import annotations

import importlib
import os
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import get_settings
from data.database import get_connection, initialize_database
from services.data_update_service import DataUpdateService
from services.screening_service import ScreeningService


REQUIRED_DEPENDENCIES = ["pandas", "numpy", "yaml", "dotenv", "streamlit", "pytest"]
CORE_MODULES = [
    "data.database",
    "services.data_update_service",
    "services.screening_service",
    "services.backtest_service",
    "ui.app",
]
BANNED_OUTPUT_EXPRESSIONS = ["买入", "卖出", "推荐", "强烈推荐", "目标价", "稳赚", "必涨", "确定性机会"]
UI_FILES = [
    PROJECT_ROOT / "ui" / "app.py",
    PROJECT_ROOT / "ui" / "pages" / "data_management_page.py",
    PROJECT_ROOT / "ui" / "pages" / "screener_page.py",
    PROJECT_ROOT / "ui" / "pages" / "stock_detail_page.py",
    PROJECT_ROOT / "ui" / "pages" / "backtest_page.py",
]
CORE_TABLES = [
    "stocks",
    "trade_calendar",
    "daily_prices",
    "daily_basic",
    "financial_indicators",
    "screening_results",
    "backtest_results",
]


def run_health_check() -> tuple[list[dict], int]:
    results: list[dict] = []
    _record(results, "python_version", sys.version_info >= (3, 11), f"{sys.version_info.major}.{sys.version_info.minor}")
    for dep in REQUIRED_DEPENDENCIES:
        _record(results, f"dependency:{dep}", _can_import(dep), dep)
    _record(results, "config_exists", (PROJECT_ROOT / "config" / "strategy_config.yaml").exists(), "strategy_config.yaml")
    _record(results, "env_exists", (PROJECT_ROOT / ".env").exists(), "copy .env.example to .env if needed", warn_only=True)
    _record(results, "env_example_exists", (PROJECT_ROOT / ".env.example").exists(), ".env.example")
    settings = get_settings()
    try:
        settings.database_path.parent.mkdir(parents=True, exist_ok=True)
        test_file = settings.database_path.parent / ".write_test"
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink()
        db_writable = True
    except Exception:
        db_writable = False
    _record(results, "database_path_writable", db_writable, str(settings.database_path))
    _record(results, "sample_data_exists", all((PROJECT_ROOT / "sample_data" / name).exists() for name in ["stocks.csv", "daily_prices.csv", "daily_basic.csv", "financial_indicators.csv", "benchmark_prices.csv"]), "sample_data")
    try:
        initialize_database()
        with get_connection() as connection:
            existing = {row["name"] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        tables_ok = set(CORE_TABLES).issubset(existing)
    except sqlite3.Error:
        tables_ok = False
    _record(results, "core_tables_exist", tables_ok, ",".join(CORE_TABLES))
    for module in CORE_MODULES:
        _record(results, f"import:{module}", _can_import(module), module)
    ui_text = "\n".join(path.read_text(encoding="utf-8") for path in UI_FILES if path.exists())
    banned_found = [word for word in BANNED_OUTPUT_EXPRESSIONS if word in ui_text]
    _record(results, "ui_banned_expressions", not banned_found, ",".join(banned_found) if banned_found else "none")
    try:
        DataUpdateService().update(mode="sample")
        screening = ScreeningService().run("20240131", top_n=2)
        sample_ok = screening["status"] == "success"
    except Exception as exc:
        sample_ok = False
        sample_message = str(exc)
    else:
        sample_message = "sample workflow ok"
    _record(results, "sample_mode_runs", sample_ok, sample_message)
    fail_count = sum(1 for item in results if item["status"] == "FAIL")
    return results, fail_count


def main() -> int:
    results, fail_count = run_health_check()
    for item in results:
        print(f"{item['status']}: {item['name']} - {item['message']}")
    warn_count = sum(1 for item in results if item["status"] == "WARN")
    print(f"summary: PASS={sum(1 for i in results if i['status']=='PASS')} WARN={warn_count} FAIL={fail_count}")
    return 1 if fail_count else 0


def _record(results: list[dict], name: str, ok: bool, message: str, warn_only: bool = False) -> None:
    status = "PASS" if ok else ("WARN" if warn_only else "FAIL")
    results.append({"name": name, "status": status, "message": message})


def _can_import(module: str) -> bool:
    try:
        importlib.import_module(module)
        return True
    except Exception:
        return False


if __name__ == "__main__":
    raise SystemExit(main())
