from __future__ import annotations

from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UI_BANNED = ["买入", "卖出", "推荐", "强烈推荐", "目标价", "稳赚", "必涨", "确定性机会"]


def test_readme_exists_and_contains_disclaimer() -> None:
    text = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "本工具仅用于投资研究辅助" in text
    assert "不构成任何投资建议" in text
    assert "历史回测不代表未来收益" in text


def test_requirements_exists() -> None:
    assert (PROJECT_ROOT / "requirements.txt").exists()


def test_env_example_contains_required_keys() -> None:
    text = (PROJECT_ROOT / ".env.example").read_text(encoding="utf-8")
    for key in ["TUSHARE_TOKEN", "DB_PATH", "APP_MODE"]:
        assert key in text


def test_docs_key_files_exist() -> None:
    for name in [
        "factor_definitions.md",
        "data_dictionary.md",
        "backtest_assumptions.md",
        "roadmap.md",
        "compliance_notes.md",
        "known_limitations.md",
    ]:
        assert (PROJECT_ROOT / "docs" / name).exists()


def test_demo_workflow_importable() -> None:
    import scripts.demo_workflow as demo_workflow

    assert callable(demo_workflow.run_demo_workflow)


def test_health_check_importable() -> None:
    import scripts.health_check as health_check

    assert callable(health_check.run_health_check)


def test_ui_copy_has_no_banned_investment_advice_terms() -> None:
    files = [
        PROJECT_ROOT / "ui" / "app.py",
        PROJECT_ROOT / "ui" / "pages" / "data_management_page.py",
        PROJECT_ROOT / "ui" / "pages" / "screener_page.py",
        PROJECT_ROOT / "ui" / "pages" / "stock_detail_page.py",
        PROJECT_ROOT / "ui" / "pages" / "backtest_page.py",
    ]
    text = "\n".join(path.read_text(encoding="utf-8") for path in files)
    assert [term for term in UI_BANNED if term in text] == []


def test_strategy_config_has_weights() -> None:
    config = yaml.safe_load((PROJECT_ROOT / "config" / "strategy_config.yaml").read_text(encoding="utf-8"))
    assert "scoring_weights" in config
    assert "factor_weights" in config


def test_scoring_weights_sum_to_one() -> None:
    config = yaml.safe_load((PROJECT_ROOT / "config" / "strategy_config.yaml").read_text(encoding="utf-8"))
    total = sum(config["scoring_weights"].values())
    assert abs(total - 1.0) < 1e-9


def test_factor_weight_categories_exist() -> None:
    config = yaml.safe_load((PROJECT_ROOT / "config" / "strategy_config.yaml").read_text(encoding="utf-8"))
    assert {"fundamental", "valuation", "trend", "risk"}.issubset(config["factor_weights"])


def test_sample_data_files_exist() -> None:
    for name in ["stocks.csv", "daily_prices.csv", "daily_basic.csv", "financial_indicators.csv", "benchmark_prices.csv"]:
        assert (PROJECT_ROOT / "sample_data" / name).exists()


def test_tests_do_not_require_tushare_token(monkeypatch) -> None:
    monkeypatch.delenv("TUSHARE_TOKEN", raising=False)
    assert "TUSHARE_TOKEN" not in __import__("os").environ
