from __future__ import annotations

import pandas as pd
import streamlit as st

from services.backtest_service import BacktestService


def render(config: dict | None = None) -> None:
    st.title("回测分析")
    st.caption("历史回测不代表未来收益。当前 MVP 未精确模拟涨跌停、部分成交、冲击成本。")
    config = config or {}
    backtest_config = config.get("backtest", {})
    with st.form("backtest_form"):
        start_date = st.text_input("开始日期", value="20231001")
        end_date = st.text_input("结束日期", value="20240131")
        top_n = st.number_input("持仓数量", min_value=1, max_value=100, value=2)
        initial_cash = st.number_input("初始资金", min_value=1000.0, value=1_000_000.0)
        st.write("交易成本配置")
        st.json({
            "buy_fee": backtest_config.get("buy_fee"),
            "sell_fee": backtest_config.get("sell_fee"),
            "stamp_tax": backtest_config.get("stamp_tax"),
            "slippage": backtest_config.get("slippage"),
        })
        submitted = st.form_submit_button("运行回测")
    if not submitted:
        return
    try:
        result = BacktestService().run(start_date, end_date, top_n=int(top_n), initial_cash=float(initial_cash))
    except Exception as exc:
        st.error(f"回测失败：{exc}")
        return
    metrics = result["metrics"]
    st.subheader("回测摘要")
    st.json({
        "backtest_id": result["backtest_id"],
        "start_date": result["start_date"],
        "end_date": result["end_date"],
        "cumulative_return": metrics["cumulative_return"],
        "annual_return": metrics["annual_return"],
        "max_drawdown": metrics["max_drawdown"],
        "sharpe": metrics["sharpe"],
        "win_rate": metrics["win_rate"],
        "trade_count": len(result["trades"]),
    })
    equity = result["equity_curve"].copy()
    if equity.empty:
        st.info("净值曲线数据不足")
    else:
        st.subheader("净值曲线")
        st.line_chart(equity.set_index("trade_date")["equity"])
        st.subheader("回撤曲线")
        curve = equity["equity"]
        drawdown = curve / curve.cummax() - 1
        st.line_chart(pd.DataFrame({"trade_date": equity["trade_date"], "drawdown": drawdown}).set_index("trade_date"))
    benchmark = result["benchmark_curve"]
    if not benchmark.empty:
        st.subheader("基准对比")
        st.line_chart(benchmark.set_index("trade_date")["benchmark_value"])
    st.subheader("交易记录")
    st.dataframe(result["trades"], use_container_width=True)
    st.download_button("下载 trades CSV", result["trades"].to_csv(index=False).encode("utf-8-sig"), "trades.csv", "text/csv")
    st.subheader("持仓记录")
    st.dataframe(result["positions"], use_container_width=True)
    st.download_button("下载 positions CSV", result["positions"].to_csv(index=False).encode("utf-8-sig"), "positions.csv", "text/csv")
    st.subheader("月度收益")
    st.dataframe(result["monthly_returns"], use_container_width=True)
    st.download_button("下载 equity curve CSV", equity.to_csv(index=False).encode("utf-8-sig"), "equity_curve.csv", "text/csv")
