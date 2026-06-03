from __future__ import annotations

import pandas as pd

from factor.common import require_columns


class TradingCalendar:
    """Trading calendar helper based on a trade_calendar DataFrame."""

    def __init__(self, calendar_df: pd.DataFrame) -> None:
        require_columns(calendar_df, ["trade_date", "is_open"], "calendar_df")
        data = calendar_df.copy()
        data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
        data["is_open"] = pd.to_numeric(data["is_open"], errors="coerce").fillna(0).astype(int)
        self.calendar_df = data.sort_values("trade_date").reset_index(drop=True)

    def get_open_dates(self, start_date: str, end_date: str) -> list[str]:
        start = _date_text(start_date)
        end = _date_text(end_date)
        data = self.calendar_df
        return data.loc[(data["trade_date"] >= start) & (data["trade_date"] <= end) & (data["is_open"] == 1), "trade_date"].tolist()

    def get_month_end_trading_dates(self, start_date: str, end_date: str) -> list[str]:
        dates = self.get_open_dates(start_date, end_date)
        if not dates:
            return []
        data = pd.DataFrame({"trade_date": dates})
        data["month"] = data["trade_date"].str[:6]
        return data.groupby("month")["trade_date"].max().tolist()

    def get_next_trading_date(self, trade_date: str) -> str:
        date = _date_text(trade_date)
        dates = self.calendar_df.loc[(self.calendar_df["trade_date"] > date) & (self.calendar_df["is_open"] == 1), "trade_date"]
        if dates.empty:
            raise ValueError(f"No next trading date found after {trade_date}.")
        return str(dates.iloc[0])

    def is_open(self, trade_date: str) -> bool:
        date = _date_text(trade_date)
        row = self.calendar_df.loc[self.calendar_df["trade_date"] == date]
        return bool(not row.empty and int(row.iloc[0]["is_open"]) == 1)


def _date_text(value: str) -> str:
    return str(value).replace("-", "")[:8]
