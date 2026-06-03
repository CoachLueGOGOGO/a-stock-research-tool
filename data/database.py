from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from config.settings import get_settings


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS stocks (
    ts_code TEXT PRIMARY KEY,
    symbol TEXT,
    name TEXT,
    exchange TEXT,
    list_date TEXT,
    industry TEXT,
    market TEXT,
    is_st INTEGER,
    status TEXT,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS trade_calendar (
    trade_date TEXT PRIMARY KEY,
    is_open INTEGER,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS daily_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_code TEXT,
    trade_date TEXT,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    pre_close REAL,
    volume REAL,
    amount REAL,
    adj_type TEXT,
    source TEXT,
    updated_at TEXT,
    UNIQUE(ts_code, trade_date, adj_type)
);

CREATE TABLE IF NOT EXISTS daily_basic (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_code TEXT,
    trade_date TEXT,
    total_mv REAL,
    circ_mv REAL,
    turnover_rate REAL,
    pe REAL,
    pb REAL,
    ps REAL,
    dv_ratio REAL,
    source TEXT,
    updated_at TEXT,
    UNIQUE(ts_code, trade_date)
);

CREATE TABLE IF NOT EXISTS financial_indicators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_code TEXT,
    report_period TEXT,
    announcement_date TEXT,
    roe REAL,
    revenue_growth REAL,
    profit_growth REAL,
    gross_margin REAL,
    net_margin REAL,
    debt_to_assets REAL,
    operating_cash_flow REAL,
    goodwill REAL,
    source TEXT,
    updated_at TEXT,
    UNIQUE(ts_code, report_period)
);

CREATE TABLE IF NOT EXISTS factor_values (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts_code TEXT,
    trade_date TEXT,
    factor_name TEXT,
    factor_value REAL,
    source TEXT,
    updated_at TEXT,
    UNIQUE(ts_code, trade_date, factor_name)
);

CREATE TABLE IF NOT EXISTS strategy_runs (
    run_id TEXT PRIMARY KEY,
    trade_date TEXT,
    strategy_name TEXT,
    config_json TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS screening_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT,
    trade_date TEXT,
    ts_code TEXT,
    total_score REAL,
    fundamental_score REAL,
    valuation_score REAL,
    trend_score REAL,
    risk_score REAL,
    selected INTEGER,
    reason_json TEXT,
    risk_json TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS backtest_results (
    backtest_id TEXT PRIMARY KEY,
    strategy_name TEXT,
    start_date TEXT,
    end_date TEXT,
    annual_return REAL,
    max_drawdown REAL,
    sharpe REAL,
    win_rate REAL,
    turnover REAL,
    benchmark TEXT,
    created_at TEXT
);

CREATE TABLE IF NOT EXISTS backtest_trades (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backtest_id TEXT,
    trade_date TEXT,
    ts_code TEXT,
    action TEXT,
    price REAL,
    shares REAL,
    amount REAL,
    fee REAL,
    tax REAL,
    slippage REAL,
    reason TEXT
);

CREATE TABLE IF NOT EXISTS backtest_positions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    backtest_id TEXT,
    trade_date TEXT,
    ts_code TEXT,
    weight REAL,
    shares REAL,
    market_value REAL
);

CREATE TABLE IF NOT EXISTS benchmark_prices (
    benchmark_code TEXT,
    trade_date TEXT,
    close REAL,
    source TEXT,
    updated_at TEXT,
    UNIQUE(benchmark_code, trade_date)
);

CREATE TABLE IF NOT EXISTS data_update_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    task_name TEXT,
    source TEXT,
    start_time TEXT,
    end_time TEXT,
    status TEXT,
    message TEXT,
    rows_affected INTEGER
);

CREATE TABLE IF NOT EXISTS data_warnings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    table_name TEXT,
    ts_code TEXT,
    trade_date TEXT,
    warning_type TEXT,
    message TEXT,
    source TEXT,
    created_at TEXT
);
"""


def get_connection(database_path: Path | None = None) -> sqlite3.Connection:
    settings = get_settings()
    path = database_path or settings.database_path
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    return connection


def create_tables(connection: sqlite3.Connection) -> None:
    connection.executescript(SCHEMA_SQL)
    _apply_lightweight_migrations(connection)
    connection.commit()


def initialize_database(database_path: Path | None = None) -> Path:
    settings = get_settings()
    path = database_path or settings.database_path
    with get_connection(path) as connection:
        create_tables(connection)
    return path


def upsert_dataframe(
    table_name: str,
    frame: pd.DataFrame,
    unique_keys: list[str],
    database_path: Path | None = None,
) -> int:
    if frame.empty:
        return 0
    missing_keys = [key for key in unique_keys if key not in frame.columns]
    if missing_keys:
        raise ValueError(f"{table_name}: missing upsert unique key columns: {missing_keys}")

    columns = frame.columns.tolist()
    quoted_columns = ", ".join(_quote(column) for column in columns)
    placeholders = ", ".join("?" for _ in columns)
    non_key_columns = [column for column in columns if column not in unique_keys]
    conflict_columns = ", ".join(_quote(column) for column in unique_keys)
    if non_key_columns:
        update_clause = ", ".join(f"{_quote(column)} = excluded.{_quote(column)}" for column in non_key_columns)
        conflict_clause = f"DO UPDATE SET {update_clause}"
    else:
        conflict_clause = "DO NOTHING"

    sql = (
        f"INSERT INTO {_quote(table_name)} ({quoted_columns}) VALUES ({placeholders}) "
        f"ON CONFLICT ({conflict_columns}) {conflict_clause}"
    )

    records = [
        tuple(None if pd.isna(value) else value for value in row)
        for row in frame.itertuples(index=False, name=None)
    ]
    try:
        with get_connection(database_path) as connection:
            connection.executemany(sql, records)
            connection.commit()
        return len(records)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to upsert {table_name}: {exc}") from exc


def insert_update_log(
    task_name: str,
    source: str,
    status: str,
    message: str,
    rows_affected: int,
    start_time: str,
    end_time: str | None = None,
    database_path: Path | None = None,
) -> None:
    end = end_time or _now()
    sql = """
    INSERT INTO data_update_logs
        (task_name, source, start_time, end_time, status, message, rows_affected)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    try:
        with get_connection(database_path) as connection:
            connection.execute(sql, (task_name, source, start_time, end, status, message, rows_affected))
            connection.commit()
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to insert data update log for {task_name}: {exc}") from exc


def insert_data_warnings(warnings: list[dict[str, Any]], database_path: Path | None = None, source: str = "unknown") -> int:
    if not warnings:
        return 0
    created_at = _now()
    rows = [
        (
            warning.get("table"),
            warning.get("ts_code"),
            warning.get("trade_date"),
            warning.get("warning_type"),
            warning.get("message"),
            source,
            created_at,
        )
        for warning in warnings
    ]
    sql = """
    INSERT INTO data_warnings
        (table_name, ts_code, trade_date, warning_type, message, source, created_at)
    VALUES (?, ?, ?, ?, ?, ?, ?)
    """
    try:
        with get_connection(database_path) as connection:
            connection.executemany(sql, rows)
            connection.commit()
        return len(rows)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to insert data warnings: {exc}") from exc


def read_table(table_name: str, database_path: Path | None = None) -> pd.DataFrame:
    try:
        with get_connection(database_path) as connection:
            return pd.read_sql_query(f"SELECT * FROM {_quote(table_name)}", connection)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to read table {table_name}: {exc}") from exc


def get_latest_update_time(table_name: str, database_path: Path | None = None) -> str | None:
    if table_name == "data_update_logs":
        sql = "SELECT MAX(end_time) AS latest_update_time FROM data_update_logs"
    else:
        sql = "SELECT MAX(updated_at) AS latest_update_time FROM " + _quote(table_name)
    try:
        with get_connection(database_path) as connection:
            row = connection.execute(sql).fetchone()
            return row["latest_update_time"] if row else None
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to get latest update time for {table_name}: {exc}") from exc


def insert_backtest_result(result: dict[str, Any], database_path: Path | None = None) -> None:
    frame = pd.DataFrame([result])
    upsert_dataframe("backtest_results", frame, ["backtest_id"], database_path)


def insert_backtest_trades(trades: pd.DataFrame, database_path: Path | None = None) -> int:
    if trades.empty:
        return 0
    try:
        with get_connection(database_path) as connection:
            trades.to_sql("backtest_trades", connection, if_exists="append", index=False)
        return len(trades)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to insert backtest trades: {exc}") from exc


def insert_backtest_positions(positions: pd.DataFrame, database_path: Path | None = None) -> int:
    if positions.empty:
        return 0
    try:
        with get_connection(database_path) as connection:
            positions.to_sql("backtest_positions", connection, if_exists="append", index=False)
        return len(positions)
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to insert backtest positions: {exc}") from exc


def read_backtest_result(backtest_id: str, database_path: Path | None = None) -> pd.DataFrame:
    try:
        with get_connection(database_path) as connection:
            return pd.read_sql_query("SELECT * FROM backtest_results WHERE backtest_id = ?", connection, params=(backtest_id,))
    except sqlite3.Error as exc:
        raise RuntimeError(f"Failed to read backtest result {backtest_id}: {exc}") from exc


def _quote(identifier: str) -> str:
    if not identifier.replace("_", "").isalnum():
        raise ValueError(f"Unsafe SQL identifier: {identifier}")
    return f'"{identifier}"'


def _now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat()


def _apply_lightweight_migrations(connection: sqlite3.Connection) -> None:
    warning_columns = {
        row["name"] if isinstance(row, sqlite3.Row) else row[1]
        for row in connection.execute("PRAGMA table_info(data_warnings)").fetchall()
    }
    if "table_name" not in warning_columns:
        connection.execute("ALTER TABLE data_warnings ADD COLUMN table_name TEXT")
