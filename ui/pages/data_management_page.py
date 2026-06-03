from __future__ import annotations

import streamlit as st

from config.settings import get_settings
from data.database import initialize_database
from services.data_update_service import DataUpdateService


def render(config: dict | None = None) -> None:
    st.title("数据管理")
    settings = get_settings()
    service = DataUpdateService()
    left, middle, right = st.columns(3)
    with left:
        if st.button("初始化数据库"):
            try:
                path = initialize_database()
                st.success(f"数据库已初始化：{path}")
            except Exception as exc:
                st.error(f"初始化失败：{exc}")
    with middle:
        if st.button("使用 sample data 更新"):
            try:
                st.json(service.update(mode="sample"))
            except Exception as exc:
                st.error(f"sample data 更新失败：{exc}")
    with right:
        if st.button("使用 Tushare 更新"):
            if not settings.tushare_token:
                st.info("未配置 TUSHARE_TOKEN，请先在 .env 中配置，或使用 sample data。")
            else:
                try:
                    st.json(service.update(mode="tushare"))
                except Exception as exc:
                    st.error(f"Tushare 更新失败：{exc}")

    try:
        status = service.get_database_status()
    except Exception as exc:
        st.info(f"数据库状态暂不可用：{exc}")
        return
    st.subheader("数据库状态")
    st.dataframe(
        [{"table": table, "rows": rows} for table, rows in status["tables"].items()],
        use_container_width=True,
    )
    st.write(f"最新更新时间：{status.get('latest_update_time') or '暂无'}")
    st.write(f"warning 数量：{status['tables'].get('data_warnings', 0)}")
    st.subheader("最近 warning")
    st.dataframe(status["recent_warnings"], use_container_width=True)
    st.subheader("最近 update logs")
    st.dataframe(status["recent_logs"], use_container_width=True)
