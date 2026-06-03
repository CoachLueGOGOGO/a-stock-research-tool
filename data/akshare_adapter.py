from __future__ import annotations

import pandas as pd

from data.datasource_base import BaseDataSource, DataSourceError


class AKShareAdapter(BaseDataSource):
    source_name = "akshare"

    def __init__(self) -> None:
        try:
            import akshare as ak
        except ModuleNotFoundError as exc:
            raise DataSourceError("The akshare package is not installed. Run: pip install akshare") from exc
        self.ak = ak

    def get_stocks(self) -> pd.DataFrame:
        raise DataSourceError("AKShare stock loading is reserved for a later data-layer iteration.")

    def get_trade_calendar(self) -> pd.DataFrame:
        raise DataSourceError("AKShare trade calendar loading is reserved for a later data-layer iteration.")

    def get_daily_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise DataSourceError("AKShare daily price loading is reserved for a later data-layer iteration.")

    def get_daily_basic(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise DataSourceError("AKShare daily basic loading is reserved for a later data-layer iteration.")

    def get_financial_indicators(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise DataSourceError("AKShare financial indicator loading is reserved for a later data-layer iteration.")

    def get_benchmark_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise DataSourceError("AKShare benchmark price loading is reserved for a later data-layer iteration.")
