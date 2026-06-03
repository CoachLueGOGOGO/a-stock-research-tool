from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import pandas as pd

from explanation.safety import validate_no_investment_advice


DISCLAIMER = "本工具仅用于投资研究辅助，不构成任何投资建议。历史数据不代表未来表现。"

FACTOR_CATEGORY = {
    "roe": "fundamental",
    "revenue_growth": "fundamental",
    "profit_growth": "fundamental",
    "gross_margin": "fundamental",
    "net_margin": "fundamental",
    "debt_to_assets": "fundamental",
    "operating_cash_flow": "fundamental",
    "pe_percentile": "valuation",
    "pb_percentile": "valuation",
    "ps_percentile": "valuation",
    "industry_pe_percentile": "valuation",
    "industry_pb_percentile": "valuation",
    "close_above_ma20": "trend",
    "close_above_ma60": "trend",
    "close_above_ma120": "trend",
    "momentum_60": "trend",
    "momentum_120": "trend",
    "relative_strength_60": "trend",
    "avg_amount_20": "risk",
    "volatility_60": "risk",
    "volatility_120": "risk",
    "max_drawdown_120": "risk",
    "low_liquidity_flag": "risk",
    "missing_factor_ratio": "risk",
}

STRENGTH_FACTORS = {
    "roe",
    "revenue_growth",
    "profit_growth",
    "gross_margin",
    "net_margin",
    "pe_percentile",
    "pb_percentile",
    "close_above_ma20",
    "close_above_ma60",
    "close_above_ma120",
    "momentum_60",
    "momentum_120",
    "relative_strength_60",
    "avg_amount_20",
}

RISK_FACTORS = {
    "debt_to_assets",
    "pe_percentile",
    "pb_percentile",
    "volatility_60",
    "volatility_120",
    "max_drawdown_120",
    "low_liquidity_flag",
    "missing_factor_ratio",
    "operating_cash_flow",
}

KEY_FACTORS = {
    "roe",
    "revenue_growth",
    "profit_growth",
    "pe_percentile",
    "pb_percentile",
    "close_above_ma60",
    "momentum_60",
    "volatility_60",
    "max_drawdown_120",
    "missing_factor_ratio",
}


@dataclass(frozen=True)
class ExplanationGenerator:
    disclaimer: str = DISCLAIMER

    def generate_for_stock(
        self,
        row: pd.Series | dict[str, Any],
        score_detail: dict[str, Any] | str | None,
        factor_values: pd.DataFrame,
        config: dict | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        """Generate structured reason_json and risk_json for one scored stock."""
        row_dict = row.to_dict() if isinstance(row, pd.Series) else dict(row)
        detail = _parse_score_detail(score_detail or row_dict.get("score_detail_json"))
        factor_lookup = _factor_lookup(factor_values)
        missing_ratio = _safe_float(row_dict.get("missing_factor_ratio"))
        invalid_score = bool(row_dict.get("invalid_score", False))
        key_strengths = self.extract_key_strengths(detail, top_n=3)
        key_risks = self.extract_key_risks(detail, factor_values, top_n=3)
        reason = {
            "why_included": [
                _message_item(factor, detail, factor_lookup, strength=True)
                for factor in key_strengths
            ],
            "key_strengths": key_strengths,
            "data_quality": _data_quality(detail, missing_ratio, invalid_score),
            "disclaimer": self.disclaimer,
        }
        risk_items = [_message_item(factor, detail, factor_lookup, strength=False) for factor in key_risks]
        if invalid_score:
            risk_items.append(
                {
                    "category": "risk",
                    "factor": "invalid_score",
                    "message": "缺失因子比例超过配置阈值，当前评分有效性需要关注",
                    "value": True,
                    "score": None,
                }
            )
        if missing_ratio is not None and missing_ratio >= float((config or {}).get("risk_control", {}).get("max_missing_factor_ratio", 0.30)):
            if "missing_factor_ratio" not in key_risks:
                risk_items.append(_message_item("missing_factor_ratio", detail, factor_lookup, strength=False))
                key_risks.append("missing_factor_ratio")
        risk = {
            "need_attention": risk_items,
            "key_risks": key_risks,
            "data_quality": _data_quality(detail, missing_ratio, invalid_score),
            "disclaimer": self.disclaimer,
        }
        validate_no_investment_advice(reason)
        validate_no_investment_advice(risk)
        return reason, risk

    def generate_batch(self, scored_df: pd.DataFrame, factor_df: pd.DataFrame, config: dict | None = None) -> pd.DataFrame:
        """Generate explanations for every row in scored_df."""
        if scored_df.empty:
            result = scored_df.copy()
            result["reason_json"] = []
            result["risk_json"] = []
            return result
        result = scored_df.copy()
        reasons = []
        risks = []
        for _, row in result.iterrows():
            detail = row.get("score_detail_json")
            stock_factors = factor_df.loc[factor_df["ts_code"].astype(str) == str(row["ts_code"])] if not factor_df.empty else factor_df
            reason, risk = self.generate_for_stock(row, detail, stock_factors, config)
            reasons.append(json.dumps(reason, ensure_ascii=False))
            risks.append(json.dumps(risk, ensure_ascii=False))
        result["reason_json"] = reasons
        result["risk_json"] = risks
        return result

    def extract_key_strengths(self, score_detail: dict[str, Any] | str | None, top_n: int = 3) -> list[str]:
        """Extract high-score strength factors from score_detail."""
        detail = _parse_score_detail(score_detail)
        candidates = []
        for factor, payload in detail.get("factors", {}).items():
            score = _safe_float(payload.get("score"))
            if factor in STRENGTH_FACTORS and score is not None and score >= 70:
                weight = _safe_float(payload.get("weight")) or 0
                candidates.append((factor, score * weight, score))
        candidates.sort(key=lambda item: (item[1], item[2]), reverse=True)
        return [factor for factor, _, _ in candidates[:top_n]]

    def extract_key_risks(
        self,
        score_detail: dict[str, Any] | str | None,
        factor_values: pd.DataFrame,
        top_n: int = 3,
    ) -> list[str]:
        """Extract low-score or explicitly risky factors from score_detail."""
        detail = _parse_score_detail(score_detail)
        candidates = []
        for factor, payload in detail.get("factors", {}).items():
            score = _safe_float(payload.get("score"))
            value = _safe_float(payload.get("value"))
            if factor in RISK_FACTORS and score is not None and score <= 45:
                candidates.append((factor, 100 - score))
            elif factor == "missing_factor_ratio" and value is not None and value > 0:
                candidates.append((factor, value * 100))
        candidates.sort(key=lambda item: item[1], reverse=True)
        return [factor for factor, _ in candidates[:top_n]]

    def validate_no_investment_advice(self, text_or_json: Any) -> None:
        validate_no_investment_advice(text_or_json)


def _parse_score_detail(score_detail: dict[str, Any] | str | None) -> dict[str, Any]:
    if isinstance(score_detail, dict):
        return score_detail
    if isinstance(score_detail, str) and score_detail.strip():
        try:
            parsed = json.loads(score_detail)
            return parsed if isinstance(parsed, dict) else {"factors": {}, "categories": {}}
        except json.JSONDecodeError:
            return {"factors": {}, "categories": {}}
    return {"factors": {}, "categories": {}}


def _factor_lookup(factor_values: pd.DataFrame) -> dict[str, Any]:
    if factor_values.empty or not {"factor_name", "factor_value"}.issubset(factor_values.columns):
        return {}
    return {
        str(row["factor_name"]): _json_value(row["factor_value"])
        for _, row in factor_values.iterrows()
    }


def _message_item(factor: str, detail: dict[str, Any], factor_lookup: dict[str, Any], strength: bool) -> dict[str, Any]:
    payload = detail.get("factors", {}).get(factor, {})
    value = _json_value(payload.get("value", factor_lookup.get(factor)))
    score = _safe_float(payload.get("score"))
    return {
        "category": FACTOR_CATEGORY.get(factor, "unknown"),
        "factor": factor,
        "message": _message_for_factor(factor, strength),
        "value": value,
        "score": score,
    }


def _message_for_factor(factor: str, strength: bool) -> str:
    strength_messages = {
        "roe": "ROE 在当前候选股票中处于较高水平",
        "revenue_growth": "营收增长率在当前候选股票中处于较高水平",
        "profit_growth": "利润增长率在当前候选股票中处于较高水平",
        "gross_margin": "毛利率在当前候选股票中处于较高水平",
        "net_margin": "净利率在当前候选股票中处于较高水平",
        "pe_percentile": "PE 分位评分较高，估值相对位置较好",
        "pb_percentile": "PB 分位评分较高，估值相对位置较好",
        "close_above_ma20": "收盘价位于 20 日均线之上",
        "close_above_ma60": "收盘价位于 60 日均线之上",
        "close_above_ma120": "收盘价位于 120 日均线之上",
        "momentum_60": "近 60 日动量在当前候选股票中处于较高水平",
        "momentum_120": "近 120 日动量在当前候选股票中处于较高水平",
        "relative_strength_60": "近 60 日相对基准表现处于较高水平",
        "avg_amount_20": "近 20 日平均成交额满足流动性条件",
    }
    risk_messages = {
        "debt_to_assets": "资产负债率指标需要关注",
        "pe_percentile": "PE 分位评分偏低，估值水平需要关注",
        "pb_percentile": "PB 分位评分偏低，估值水平需要关注",
        "volatility_60": "近 60 日波动率较高，价格波动需要关注",
        "volatility_120": "近 120 日波动率较高，价格波动需要关注",
        "max_drawdown_120": "近 120 日回撤幅度需要关注",
        "low_liquidity_flag": "流动性指标显示成交额条件需要关注",
        "missing_factor_ratio": "缺失因子比例需要关注",
        "operating_cash_flow": "经营现金流指标需要关注",
    }
    return (strength_messages if strength else risk_messages).get(factor, "该因子表现需要结合其他指标审慎查看")


def _data_quality(detail: dict[str, Any], missing_ratio: float | None, invalid_score: bool) -> dict[str, Any]:
    factors = detail.get("factors", {})
    missing_key_factors = [
        factor for factor in KEY_FACTORS
        if factor in factors and factors[factor].get("score") is None
    ]
    missing_categories = [
        category for category, score in detail.get("categories", {}).items()
        if score is None
    ]
    return {
        "missing_factor_ratio": missing_ratio,
        "has_missing_key_factors": bool(missing_key_factors),
        "missing_key_factors": missing_key_factors,
        "invalid_score": invalid_score,
        "missing_categories": missing_categories,
        "notes": _quality_notes(missing_ratio, invalid_score, missing_key_factors, missing_categories),
    }


def _quality_notes(
    missing_ratio: float | None,
    invalid_score: bool,
    missing_key_factors: list[str],
    missing_categories: list[str],
) -> list[str]:
    notes = []
    if missing_ratio is not None and missing_ratio > 0:
        notes.append("存在部分因子缺失，评分解释应结合数据完整性查看")
    if invalid_score:
        notes.append("缺失因子比例超过配置阈值，评分有效性需要关注")
    if missing_key_factors:
        notes.append("存在关键因子缺失")
    if missing_categories:
        notes.append("存在类别分数缺失，可能与财务数据不足或技术指标窗口不足有关")
    return notes


def _safe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _json_value(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        return value.item()
    return value
