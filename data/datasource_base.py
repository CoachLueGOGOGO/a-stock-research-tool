from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd


class DataSourceError(RuntimeError):
    """Raised when a data source cannot provide requested data."""


class BaseDataSource(ABC):
    """Abstract interface for market data providers.

    Data sources return DataFrames only. They do not clean data and do not write
    to the database; that orchestration belongs to the service layer.
    """

    source_name: str

    @abstractmethod
    def get_stocks(self) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def get_trade_calendar(self) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def get_daily_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def get_daily_basic(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def get_financial_indicators(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise NotImplementedError

    @abstractmethod
    def get_benchmark_prices(self, start_date: str | None, end_date: str | None) -> pd.DataFrame:
        raise NotImplementedError


# Backward-compatible alias from the step-2 skeleton.
DataSourceAdapter = BaseDataSource
