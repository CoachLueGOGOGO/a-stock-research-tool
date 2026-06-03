from __future__ import annotations

import json

import streamlit as st

from services.stock_detail_service import StockDetailService


def render(config: dict | None = None) -> None:
    st.title("股票详情")
    ts_code = st.text_input("股票代码", value="000001.SZ")
    if not ts_code:
        return
    detail = StockDetailService().get_stock_detail(ts_code)
    if detail.get("status") != "success":
        st.info(detail.get("message", "数据不足"))
        return
    st.subheader("基础信息")
    st.json(detail["basic"])
    price = detail["price_history"]["data"]
    st.subheader("价格走势")
    if price.empty:
        st.info(detail["price_history"].get("message", "数据不足"))
    else:
        chart_cols = [column for column in ["close", "ma_20", "ma_60", "ma_120"] if column in price.columns]
        chart = price.set_index("trade_date")[chart_cols]
        st.line_chart(chart)
    st.subheader("最近财务指标")
    st.json(detail["financials"].get("data") or {"message": detail["financials"].get("message")})
    st.subheader("最近估值指标")
    st.json(detail["daily_basic"].get("data") or {"message": detail["daily_basic"].get("message")})
    st.subheader("最近一次筛选结果")
    screening = detail["screening"]
    if screening["status"] != "success":
        st.info(screening.get("message", "暂无筛选记录"))
    else:
        data = screening["data"]
        score_keys = ["total_score", "fundamental_score", "valuation_score", "trend_score", "risk_score"]
        st.json({key: data.get(key) for key in score_keys})
        reason = data.get("reason_json", {})
        risk = data.get("risk_json", {})
        st.write("关键优势因子：", ", ".join(reason.get("key_strengths", [])))
        st.write("关键风险因子：", ", ".join(risk.get("key_risks", [])))
        st.subheader("数据质量提示")
        st.json(reason.get("data_quality", {}))
