from __future__ import annotations

from datetime import datetime

import pandas as pd

from config.settings import get_settings
from data.datasource_base import BaseDataSource, DataSourceError


class TushareAdapter(BaseDataSource):
    source_name = "tushare"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.tushare_token:
            raise DataSourceError("TUSHARE_TOKEN is not configured. Set it in .env or use --mode sample.")
        try:
            import tushare as ts
        except ModuleNotFoundError as exc:
            raise DataSourceError("The tushare package is not installed. Run: pip install tushare") from exc

        self.token = settings.tushare_token
        ts.set_token(self.token)
        self.pro = ts.pro_api(self.token)

    def get_stocks(self) -> pd.DataFrame:
        frame = self.pro.stock_basic(
            exchange="",
            list_status="L",
            fields="ts_code,symbol,name,area,industry,market,list_date,exchange,list_status",
        )
        frame = frame.rename(columns={"list_status": "status"})
        frame["is_st"] = frame["name"].astype(str).str.contains("ST").astype(int)
        frame["updated_at"] = _now()
        return frame[
            ["ts_code", "symbol", "name", "exchange", "list_date", "industry", "market", "is_st", "status", "updated_at"]
        ]

    def get_trade_calendar(self) -> pd.DataFrame:
        frame = self.pro.trade_cal(exchange="SSE", fields="cal_date,is_open")
        frame = frame.rename(columns={"cal_date": "trade_date"})
        frame["updated_at"] = _now()
        return frame[["trade_date", "is_open", "updated_at"]]

    def get_daily_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        _require_dates(start_date, end_date, "get_daily_prices")
        frame = self.pro.daily(start_date=start_date, end_date=end_date)
        frame = frame.rename(columns={"vol": "volume"})
        frame["adj_type"] = "raw"
        frame["source"] = self.source_name
        frame["updated_at"] = _now()
        return frame[
            [
                "ts_code",
                "trade_date",
                "open",
                "high",
                "low",
                "close",
                "pre_close",
                "volume",
                "amount",
                "adj_type",
                "source",
                "updated_at",
            ]
        ]

    def get_daily_basic(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        _require_dates(start_date, end_date, "get_daily_basic")
        frame = self.pro.daily_basic(start_date=start_date, end_date=end_date)
        frame["source"] = self.source_name
        frame["updated_at"] = _now()
        columns = ["ts_code", "trade_date", "total_mv", "circ_mv", "turnover_rate", "pe", "pb", "ps", "dv_ratio"]
        return frame[[*columns, "source", "updated_at"]]

    def get_financial_indicators(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        _require_dates(start_date, end_date, "get_financial_indicators")
        frame = self.pro.fina_indicator(start_date=start_date, end_date=end_date)
        rename_map = {
            "end_date": "report_period",
            "ann_date": "announcement_date",
            "or_yoy": "revenue_growth",
            "profit_to_gr": "profit_growth",
            "grossprofit_margin": "gross_margin",
            "netprofit_margin": "net_margin",
            "debt_to_assets": "debt_to_assets",
            "net_cash_flows_oper_act": "operating_cash_flow",
        }
        frame = frame.rename(columns=rename_map)
        if "goodwill" not in frame.columns:
            frame["goodwill"] = None
        frame["source"] = self.source_name
        frame["updated_at"] = _now()
        return frame[
            [
                "ts_code",
                "report_period",
                "announcement_date",
                "roe",
                "revenue_growth",
                "profit_growth",
                "gross_margin",
                "net_margin",
                "debt_to_assets",
                "operating_cash_flow",
                "goodwill",
                "source",
                "updated_at",
            ]
        ]

    def get_benchmark_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        _require_dates(start_date, end_date, "get_benchmark_prices")
        frames = []
        for code in ["000300.SH", "000905.SH"]:
            frame = self.pro.index_daily(ts_code=code, start_date=start_date, end_date=end_date)
            frame = frame.rename(columns={"ts_code": "benchmark_code"})
            frames.append(frame[["benchmark_code", "trade_date", "close"]])
        result = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        result["source"] = self.source_name
        result["updated_at"] = _now()
        return result[["benchmark_code", "trade_date", "close", "source", "updated_at"]]


def _require_dates(start_date: str | None, end_date: str | None, method_name: str) -> None:
    if not start_date or not end_date:
        raise DataSourceError(f"{method_name} requires --start-date and --end-date in tushare mode.")


def _now() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat()
