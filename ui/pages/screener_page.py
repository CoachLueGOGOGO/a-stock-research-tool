from __future__ import annotations

import json

import streamlit as st

from services.screening_service import ScreeningService


def render(config: dict | None = None) -> None:
    st.title("股票筛选")
    st.caption("评分只是研究排序依据，不构成投资建议。")
    config = dict(config or {})
    stock_pool = dict(config.get("stock_pool", {}))
    with st.form("screener_form"):
        trade_date = st.text_input("交易日期", value="20240131")
        top_n = st.number_input("展示数量", min_value=1, max_value=100, value=20)
        stock_pool["exclude_st"] = st.checkbox("剔除 ST", value=bool(stock_pool.get("exclude_st", True)))
        stock_pool["min_listed_days"] = st.number_input("最小上市天数", min_value=0, value=int(stock_pool.get("min_listed_days", 250)))
        stock_pool["min_avg_amount_20d"] = st.number_input("最小 20 日平均成交额", min_value=0.0, value=float(stock_pool.get("min_avg_amount_20d", 50000000)))
        industry_text = st.text_input("行业过滤，逗号分隔", value="")
        stock_pool["allowed_industries"] = [item.strip() for item in industry_text.split(",") if item.strip()]
        col1, col2 = st.columns(2)
        with col1:
            min_total_mv = st.text_input("最小市值，留空不限", value="")
        with col2:
            max_total_mv = st.text_input("最大市值，留空不限", value="")
        stock_pool["min_total_mv"] = float(min_total_mv) if min_total_mv else None
        stock_pool["max_total_mv"] = float(max_total_mv) if max_total_mv else None
        submitted = st.form_submit_button("运行筛选")
    if not submitted:
        return
    run_config = dict(config)
    run_config["stock_pool"] = stock_pool
    try:
        result = ScreeningService().run(trade_date, top_n=int(top_n), strategy_config=run_config)
    except Exception as exc:
        st.error(f"筛选失败：{exc}")
        return
    st.subheader("筛选摘要")
    st.json({k: v for k, v in result.items() if k not in {"results"}})
    display = result["results"].copy()
    display["key_strengths"] = display["reason_json"].map(lambda value: ",".join(json.loads(value).get("key_strengths", [])))
    display["key_risks"] = display["risk_json"].map(lambda value: ",".join(json.loads(value).get("key_risks", [])))
    columns = [
        "ts_code",
        "name",
        "total_score",
        "fundamental_score",
        "valuation_score",
        "trend_score",
        "risk_score",
        "missing_factor_ratio",
        "key_strengths",
        "key_risks",
    ]
    st.dataframe(display[[column for column in columns if column in display.columns]], use_container_width=True)
    st.subheader("剔除原因统计")
    st.json(result.get("excluded_summary", {}).get("reasons", {}))
    st.download_button("下载筛选结果 CSV", display.to_csv(index=False).encode("utf-8-sig"), "screening_results.csv", "text/csv")
