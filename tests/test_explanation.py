from __future__ import annotations

import json

import pandas as pd
import pytest

from explanation.explanation_generator import ExplanationGenerator
from explanation.safety import validate_no_investment_advice


def test_high_fundamental_factor_enters_why_included() -> None:
    reason, _ = _generator().generate_for_stock(_row(), _detail(), _factor_values())
    factors = [item["factor"] for item in reason["why_included"]]
    assert "roe" in factors


def test_high_trend_factor_enters_why_included() -> None:
    reason, _ = _generator().generate_for_stock(_row(), _detail(), _factor_values())
    factors = [item["factor"] for item in reason["why_included"]]
    assert "momentum_60" in factors


def test_high_risk_factor_enters_need_attention() -> None:
    _, risk = _generator().generate_for_stock(_row(), _detail(), _factor_values())
    factors = [item["factor"] for item in risk["need_attention"]]
    assert "volatility_60" in factors


def test_high_missing_factor_ratio_enters_data_quality() -> None:
    row = _row(missing_factor_ratio=0.5)
    reason, risk = _generator().generate_for_stock(row, _detail(), _factor_values(), {"risk_control": {"max_missing_factor_ratio": 0.3}})
    assert reason["data_quality"]["missing_factor_ratio"] == 0.5
    assert any(item["factor"] == "missing_factor_ratio" for item in risk["need_attention"])


def test_invalid_score_enters_risk_prompt() -> None:
    row = _row(invalid_score=True)
    _, risk = _generator().generate_for_stock(row, _detail(), _factor_values())
    assert any(item["factor"] == "invalid_score" for item in risk["need_attention"])
    assert risk["data_quality"]["invalid_score"] is True


def test_output_contains_disclaimer() -> None:
    reason, risk = _generator().generate_for_stock(_row(), _detail(), _factor_values())
    assert "disclaimer" in reason
    assert "disclaimer" in risk


def test_output_does_not_contain_banned_expression() -> None:
    reason, risk = _generator().generate_for_stock(_row(), _detail(), _factor_values())
    validate_no_investment_advice(reason)
    validate_no_investment_advice(risk)


def test_validate_no_investment_advice_blocks_banned_words() -> None:
    with pytest.raises(ValueError, match="banned"):
        validate_no_investment_advice({"message": "目标价不可出现"})


def test_generate_batch_handles_empty_dataframe() -> None:
    result = _generator().generate_batch(pd.DataFrame(), pd.DataFrame())
    assert result.empty
    assert "reason_json" in result.columns
    assert "risk_json" in result.columns


def test_generate_batch_handles_missing_score_detail_json() -> None:
    scored = pd.DataFrame([{"ts_code": "A", "trade_date": "20240131", "missing_factor_ratio": 0.0, "invalid_score": False}])
    result = _generator().generate_batch(scored, pd.DataFrame())
    reason = json.loads(result.loc[0, "reason_json"])
    assert reason["why_included"] == []


def test_reason_and_risk_json_are_serializable() -> None:
    reason, risk = _generator().generate_for_stock(_row(), _detail(), _factor_values())
    json.dumps(reason, ensure_ascii=False)
    json.dumps(risk, ensure_ascii=False)


def _generator() -> ExplanationGenerator:
    return ExplanationGenerator()


def _row(missing_factor_ratio: float = 0.1, invalid_score: bool = False) -> pd.Series:
    return pd.Series(
        {
            "ts_code": "A",
            "trade_date": "20240131",
            "missing_factor_ratio": missing_factor_ratio,
            "invalid_score": invalid_score,
        }
    )


def _detail() -> dict:
    return {
        "factors": {
            "roe": {"value": 18.5, "score": 90.0, "weight": 0.25, "category": "fundamental"},
            "momentum_60": {"value": 0.12, "score": 88.0, "weight": 0.25, "category": "trend"},
            "volatility_60": {"value": 0.035, "score": 30.0, "weight": 0.25, "category": "risk"},
            "missing_factor_ratio": {"value": 0.1, "score": 80.0, "weight": 0.1, "category": "risk"},
        },
        "categories": {"fundamental": 90.0, "trend": 88.0, "risk": 55.0},
    }


def _factor_values() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "ts_code": ["A", "A", "A"],
            "trade_date": ["20240131"] * 3,
            "factor_name": ["roe", "momentum_60", "volatility_60"],
            "factor_value": [18.5, 0.12, 0.035],
        }
    )
