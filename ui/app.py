from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config.settings import get_settings, load_strategy_config
from services.data_update_service import DataUpdateService
from ui.pages import backtest_page, data_management_page, screener_page, stock_detail_page


RISK_TEXT = "本工具仅用于投资研究辅助，不构成任何投资建议。历史数据和回测结果不代表未来表现。"


def main() -> None:
    settings = get_settings()
    config = load_strategy_config()
    st.set_page_config(page_title="A 股研究辅助工具", layout="wide")
    st.sidebar.title("A 股研究辅助工具")
    mode = "real data" if settings.tushare_token else "demo/sample data"
    st.sidebar.caption(f"当前模式：{mode}")
    st.sidebar.caption(f"数据库：{settings.database_path}")
    page = st.sidebar.radio("页面", ["首页", "数据管理", "股票筛选", "股票详情", "回测分析"])
    st.warning(RISK_TEXT)

    if page == "首页":
        render_home()
    elif page == "数据管理":
        data_management_page.render(config=config)
    elif page == "股票筛选":
        screener_page.render(config=config)
    elif page == "股票详情":
        stock_detail_page.render(config=config)
    elif page == "回测分析":
        backtest_page.render(config=config)


def render_home() -> None:
    st.title("A 股研究辅助工具")
    st.write("本地运行的 A 股研究辅助系统，用于数据整理、规则筛选、评分解释和历史回测研究。")
    st.subheader("当前功能")
    st.write("数据管理、股票筛选、股票详情、回测分析。")
    st.subheader("使用流程")
    st.write("先在数据管理页初始化数据库并导入 sample data，再运行筛选或回测。")
    try:
        status = DataUpdateService().get_database_status()
        st.subheader("数据库状态摘要")
        st.dataframe(_status_frame(status), use_container_width=True)
    except Exception as exc:
        st.info(f"数据库状态暂不可用：{exc}")


def _status_frame(status: dict) -> object:
    import pandas as pd

    return pd.DataFrame(
        [{"table": table, "rows": rows} for table, rows in status.get("tables", {}).items()]
    )


if __name__ == "__main__":
    main()
