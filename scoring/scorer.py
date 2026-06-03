from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pandas as pd

from factor.common import require_columns, to_factor_long
from scoring.normalization import normalize_factor_values


DEFAULT_DIRECTION_MAP = {
    "debt_to_assets": False,
    "pe": False,
    "pb": False,
    "ps": False,
    "volatility_60": False,
    "volatility_120": False,
    "max_drawdown_120": True,
    "low_liquidity_flag": False,
    "missing_factor_ratio": False,
}


@dataclass(frozen=True)
class ScoreCalculator:
    factor_weights: dict[str, dict[str, float]]
    category_weights: dict[str, float]
    factor_direction_map: dict[str, bool] | None = None
    missing_value_policy: str = "renormalize"
    max_missing_factor_ratio: float = 0.30

    def calculate(self, factors: pd.DataFrame) -> pd.DataFrame:
        """Calculate category scores and total score from wide or long factor values."""
        factor_values = self._as_long(factors)
        if factor_values.empty:
            return pd.DataFrame(
                columns=[
                    "ts_code",
                    "trade_date",
                    "fundamental_score",
                    "valuation_score",
                    "trend_score",
                    "risk_score",
                    "total_score",
                    "missing_factor_ratio",
                    "invalid_score",
                    "selected",
                    "score_detail_json",
                ]
            )
        direction_map = {**DEFAULT_DIRECTION_MAP, **(self.factor_direction_map or {})}
        normalized = normalize_factor_values(factor_values, direction_map)
        expected_factors = self._expected_factor_names()
        rows = []
        for (ts_code, trade_date), group in normalized.groupby(["ts_code", "trade_date"], sort=False):
            category_scores: dict[str, float | None] = {}
            detail: dict[str, Any] = {"factors": {}, "categories": {}}
            present = group.set_index("factor_name")
            missing_count = 0
            for category, weights in self.factor_weights.items():
                weighted_values = []
                available_weights = []
                for factor_name, raw_weight in weights.items():
                    factor_rows = present.loc[[factor_name]] if factor_name in present.index else pd.DataFrame()
                    if factor_rows.empty:
                        missing_count += 1
                        detail["factors"][factor_name] = {"value": None, "score": None, "weight": raw_weight, "category": category}
                        continue
                    factor_row = factor_rows.iloc[-1]
                    factor_score = factor_row["factor_score"]
                    factor_value = factor_row["factor_value"]
                    if pd.isna(factor_score):
                        missing_count += 1
                        detail["factors"][factor_name] = {
                            "value": _json_value(factor_value),
                            "score": None,
                            "weight": raw_weight,
                            "category": category,
                        }
                        continue
                    weighted_values.append(float(factor_score) * float(raw_weight))
                    available_weights.append(float(raw_weight))
                    detail["factors"][factor_name] = {
                        "value": _json_value(factor_value),
                        "score": float(factor_score),
                        "weight": float(raw_weight),
                        "category": category,
                    }
                category_score = None
                if available_weights:
                    category_score = sum(weighted_values) / sum(available_weights)
                category_scores[category] = category_score
                detail["categories"][category] = category_score
            missing_ratio = missing_count / len(expected_factors) if expected_factors else 0.0
            total_score = self._weighted_total(category_scores)
            invalid_score = missing_ratio > self.max_missing_factor_ratio or total_score is None
            rows.append(
                {
                    "ts_code": ts_code,
                    "trade_date": trade_date,
                    "fundamental_score": category_scores.get("fundamental"),
                    "valuation_score": category_scores.get("valuation"),
                    "trend_score": category_scores.get("trend"),
                    "risk_score": category_scores.get("risk"),
                    "total_score": total_score,
                    "missing_factor_ratio": missing_ratio,
                    "invalid_score": bool(invalid_score),
                    "selected": not bool(invalid_score),
                    "score_detail_json": json.dumps(detail, ensure_ascii=False),
                }
            )
        return pd.DataFrame(rows)

    def _as_long(self, factors: pd.DataFrame) -> pd.DataFrame:
        if factors.empty:
            return pd.DataFrame(columns=["ts_code", "trade_date", "factor_name", "factor_value"])
        if {"ts_code", "trade_date", "factor_name", "factor_value"}.issubset(factors.columns):
            return factors[["ts_code", "trade_date", "factor_name", "factor_value"]].copy()
        require_columns(factors, ["ts_code", "trade_date"], "factors")
        factor_columns = [column for column in factors.columns if column not in {"ts_code", "trade_date"}]
        return to_factor_long(factors, ["ts_code", "trade_date"], factor_columns)

    def _expected_factor_names(self) -> list[str]:
        return [factor for weights in self.factor_weights.values() for factor in weights.keys()]

    def _weighted_total(self, category_scores: dict[str, float | None]) -> float | None:
        weighted = []
        weights = []
        normalized_category_weights = _normalize_weights(self.category_weights)
        for category, weight in normalized_category_weights.items():
            score = category_scores.get(category)
            if score is None or pd.isna(score):
                continue
            weighted.append(float(score) * float(weight))
            weights.append(float(weight))
        if not weights:
            return None
        return sum(weighted) / sum(weights)


def _normalize_weights(weights: dict[str, float]) -> dict[str, float]:
    total = sum(float(value) for value in weights.values())
    if total <= 0:
        raise ValueError("Weight total must be positive.")
    return {key: float(value) / total for key, value in weights.items()}


def _json_value(value: Any) -> Any:
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value
