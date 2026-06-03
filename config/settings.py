from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import yaml
except ModuleNotFoundError:
    yaml = None

try:
    from dotenv import load_dotenv
except ModuleNotFoundError:
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STRATEGY_CONFIG: dict[str, Any] = {
    "stock_pool": {
        "exclude_st": True,
        "exclude_suspended": True,
        "min_listed_days": 250,
        "min_avg_amount_20d": 50000000,
    },
    "scoring_weights": {
        "fundamental": 0.40,
        "valuation": 0.20,
        "trend": 0.25,
        "risk": 0.15,
    },
    "backtest": {
        "rebalance_frequency": "monthly",
        "holding_count": 20,
        "buy_fee": 0.0003,
        "sell_fee": 0.0003,
        "stamp_tax": 0.0005,
        "slippage": 0.0005,
    },
    "risk_control": {"max_missing_factor_ratio": 0.30},
    "paths": {
        "database": "data/a_stock_research.db",
        "sample_data_dir": "sample_data",
    },
    "disclaimer": {
        "text": "本工具仅用于投资研究辅助，不构成任何投资建议。历史回测不代表未来收益。",
    },
}


@dataclass(frozen=True)
class Settings:
    project_root: Path
    database_path: Path
    strategy_config_path: Path
    tushare_token: str | None
    app_mode: str


def get_settings() -> Settings:
    if load_dotenv is not None:
        load_dotenv(PROJECT_ROOT / ".env")
    database_path = Path(os.getenv("DB_PATH") or os.getenv("DATABASE_PATH", "data/a_stock_research.db"))
    strategy_config_path = Path(os.getenv("STRATEGY_CONFIG_PATH", "config/strategy_config.yaml"))

    if not database_path.is_absolute():
        database_path = PROJECT_ROOT / database_path
    if not strategy_config_path.is_absolute():
        strategy_config_path = PROJECT_ROOT / strategy_config_path

    return Settings(
        project_root=PROJECT_ROOT,
        database_path=database_path,
        strategy_config_path=strategy_config_path,
        tushare_token=os.getenv("TUSHARE_TOKEN") or None,
        app_mode=os.getenv("APP_MODE", "demo"),
    )


def load_strategy_config(path: Path | None = None) -> dict[str, Any]:
    settings = get_settings()
    config_path = path or settings.strategy_config_path
    if not config_path.exists():
        raise FileNotFoundError(f"Strategy config not found: {config_path}")
    if yaml is None:
        return DEFAULT_STRATEGY_CONFIG
    with config_path.open("r", encoding="utf-8") as file:
        loaded = yaml.safe_load(file) or {}
    if not isinstance(loaded, dict):
        raise ValueError(f"Strategy config must be a mapping: {config_path}")
    return loaded
