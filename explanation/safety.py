from __future__ import annotations

import json
from typing import Any


BANNED_EXPRESSIONS = [
    "买入",
    "卖出",
    "推荐",
    "强烈推荐",
    "荐股",
    "稳赚",
    "必涨",
    "明天上涨",
    "目标价",
    "抄底",
    "逃顶",
    "低风险高收益",
    "保证收益",
    "确定性机会",
]


def validate_no_investment_advice(text_or_json: Any) -> None:
    """Raise when generated explanation contains banned investment-advice wording."""
    text = json.dumps(text_or_json, ensure_ascii=False) if not isinstance(text_or_json, str) else text_or_json
    found = [phrase for phrase in BANNED_EXPRESSIONS if phrase in text]
    if found:
        raise ValueError(f"Explanation contains banned investment-advice wording: {found}")
