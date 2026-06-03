from __future__ import annotations

import json

import pandas as pd

from scoring.normalization import minmax_score, percentile_score
from scoring.scorer import ScoreCalculator


FACTOR_WEIGHTS = {
    "fundamental": {"roe": 1.0},
    "valuation": {"pe_percentile": 1.0},
    "trend": {"momentum_60": 1.0},
    "risk": {"volatility_60": 1.0},
}
CATEGORY_WEIGHTS = {"fundamental": 0.4, "valuation": 0.2, "trend": 0.2, "risk": 0.2}


def test_positive_factor_normalization() -> None:
    scores = percentile_score(pd.Series([1, 2, 3]), higher_is_better=True)
    assert scores.tolist() == [0.0, 50.0, 100.0]


def test_reverse_factor_normalization() -> None:
    scores = percentile_score(pd.Series([1, 2, 3]), higher_is_better=False)
    assert scores.tolist() == [100.0, 50.0, 0.0]


def test_single_value_column_is_stable() -> None:
    assert minmax_score(pd.Series([5])).iloc[0] == 50


def test_all_empty_column_is_stable() -> None:
    assert minmax_score(pd.Series([None, None])).isna().all()


def test_category_scores_are_calculated() -> None:
    result = _calculator().calculate(_factors())
    row_b = result.loc[result["ts_code"] == "B"].iloc[0]
    assert row_b["fundamental_score"] == 100
    assert row_b["valuation_score"] == 100
    assert row_b["trend_score"] == 100


def test_risk_score_low_risk_is_high_score() -> None:
    result = _calculator().calculate(_factors())
    row_b = result.loc[result["ts_code"] == "B"].iloc[0]
    assert row_b["risk_score"] == 100


def test_total_score_weights() -> None:
    result = _calculator().calculate(_factors())
    row_b = result.loc[result["ts_code"] == "B"].iloc[0]
    assert row_b["total_score"] == 100


def test_missing_factor_ratio_marks_invalid() -> None:
    factors = _factors()
    factors = factors.loc[~((factors["ts_code"] == "A") & (factors["factor_name"].isin(["roe", "pe_percentile", "momentum_60"])))]
    result = _calculator(max_missing=0.2).calculate(factors)
    row_a = result.loc[result["ts_code"] == "A"].iloc[0]
    assert bool(row_a["invalid_score"]) is True
    assert bool(row_a["selected"]) is False


def test_score_detail_json_is_parseable() -> None:
    result = _calculator().calculate(_factors())
    parsed = json.loads(result.iloc[0]["score_detail_json"])
    assert "factors" in parsed
    assert "categories" in parsed


def test_min_max_normalize_backward_compatibility() -> None:
    from scoring.normalization import min_max_normalize

    assert min_max_normalize([10, 20, 30]) == [0.0, 50.0, 100.0]


def test_min_max_normalize_constant_backward_compatibility() -> None:
    from scoring.normalization import min_max_normalize

    assert min_max_normalize([5, 5, 5]) == [50.0, 50.0, 50.0]


def _calculator(max_missing: float = 0.3) -> ScoreCalculator:
    return ScoreCalculator(FACTOR_WEIGHTS, CATEGORY_WEIGHTS, max_missing_factor_ratio=max_missing)


def _factors() -> pd.DataFrame:
    rows = []
    values = {
        "A": {"roe": 1, "pe_percentile": 10, "momentum_60": 1, "volatility_60": 3},
        "B": {"roe": 2, "pe_percentile": 20, "momentum_60": 2, "volatility_60": 1},
    }
    for ts_code, factor_map in values.items():
        for factor_name, factor_value in factor_map.items():
            rows.append(
                {
                    "ts_code": ts_code,
                    "trade_date": "20240131",
                    "factor_name": factor_name,
                    "factor_value": factor_value,
                }
            )
    return pd.DataFrame(rows)
