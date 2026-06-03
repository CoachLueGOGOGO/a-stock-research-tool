from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from data.database import read_table
from factor.technical_factors import compute_technical_factors


@dataclass(frozen=True)
class StockDetailService:
    database_path: Path | None = None

    def get_stock_basic(self, ts_code: str) -> dict[str, Any]:
        stocks = read_table("stocks", self.database_path)
        if stocks.empty:
            return {"status": "not_found", "message": "stocks table is empty", "data": None}
        row = stocks.loc[stocks["ts_code"].astype(str) == str(ts_code)]
        if row.empty:
            return {"status": "not_found", "message": f"stock not found: {ts_code}", "data": None}
        return {"status": "success", "data": row.iloc[0].to_dict()}

    def get_price_history(self, ts_code: str, start_date: str | None = None, end_date: str | None = None) -> dict[str, Any]:
        prices = read_table("daily_prices", self.database_path)
        if prices.empty:
            return {"status": "empty", "message": "daily_prices table is empty", "data": pd.DataFrame()}
        data = prices.loc[prices["ts_code"].astype(str) == str(ts_code)].copy()
        data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
        if start_date:
            data = data.loc[data["trade_date"] >= str(start_date).replace("-", "")[:8]]
        if end_date:
            data = data.loc[data["trade_date"] <= str(end_date).replace("-", "")[:8]]
        if data.empty:
            return {"status": "empty", "message": "price history is empty for this stock", "data": data}
        factors = compute_technical_factors(data[["ts_code", "trade_date", "close"]])
        result = data.merge(factors[["ts_code", "trade_date", "ma_20", "ma_60", "ma_120"]], on=["ts_code", "trade_date"], how="left")
        return {"status": "success", "data": result.sort_values("trade_date")}

    def get_latest_financials(self, ts_code: str) -> dict[str, Any]:
        financials = read_table("financial_indicators", self.database_path)
        data = financials.loc[financials["ts_code"].astype(str) == str(ts_code)].copy() if not financials.empty else financials
        if data.empty:
            return {"status": "empty", "message": "financial data is empty", "data": None}
        data = data.sort_values(["announcement_date", "report_period"])
        return {"status": "success", "data": data.iloc[-1].to_dict()}

    def get_latest_daily_basic(self, ts_code: str) -> dict[str, Any]:
        basics = read_table("daily_basic", self.database_path)
        data = basics.loc[basics["ts_code"].astype(str) == str(ts_code)].copy() if not basics.empty else basics
        if data.empty:
            return {"status": "empty", "message": "daily basic data is empty", "data": None}
        data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
        data = data.sort_values("trade_date")
        return {"status": "success", "data": data.iloc[-1].to_dict()}

    def get_latest_screening_result(self, ts_code: str) -> dict[str, Any]:
        screening = read_table("screening_results", self.database_path)
        data = screening.loc[screening["ts_code"].astype(str) == str(ts_code)].copy() if not screening.empty else screening
        if data.empty:
            return {"status": "empty", "message": "screening result is empty", "data": None}
        data = data.sort_values("created_at")
        row = data.iloc[-1].to_dict()
        for key in ["reason_json", "risk_json"]:
            try:
                row[key] = json.loads(row[key]) if row.get(key) else {}
            except json.JSONDecodeError:
                row[key] = {}
        return {"status": "success", "data": row}

    def get_stock_detail(self, ts_code: str) -> dict[str, Any]:
        basic = self.get_stock_basic(ts_code)
        if basic["status"] != "success":
            return {"status": "not_found", "message": basic["message"]}
        return {
            "status": "success",
            "basic": basic["data"],
            "price_history": self.get_price_history(ts_code),
            "financials": self.get_latest_financials(ts_code),
            "daily_basic": self.get_latest_daily_basic(ts_code),
            "screening": self.get_latest_screening_result(ts_code),
        }
