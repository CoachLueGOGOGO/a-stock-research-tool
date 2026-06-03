from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from factor.common import require_columns


@dataclass(frozen=True)
class ExecutionDecision:
    can_trade: bool
    reason: str


class ExecutionModel:
    """MVP execution model using open price, slippage, fees, and stamp tax."""

    def can_buy(self, ts_code: str, trade_date: str, price_df: pd.DataFrame) -> ExecutionDecision:
        return self._can_trade(ts_code, trade_date, price_df, "buy")

    def can_sell(self, ts_code: str, trade_date: str, price_df: pd.DataFrame) -> ExecutionDecision:
        return self._can_trade(ts_code, trade_date, price_df, "sell")

    def get_execution_price(self, ts_code: str, trade_date: str, price_df: pd.DataFrame, side: str, config: dict | None = None) -> float:
        decision = self._can_trade(ts_code, trade_date, price_df, side)
        if not decision.can_trade:
            raise ValueError(decision.reason)
        open_price = self._row(ts_code, trade_date, price_df)["open"]
        slippage = float((config or {}).get("slippage", 0))
        return float(open_price) * (1 + slippage if side == "buy" else 1 - slippage)

    def calculate_transaction_cost(self, amount: float, side: str, config: dict) -> dict[str, float]:
        if amount < 0:
            raise ValueError("Transaction amount must not be negative.")
        fee_rate = float(config.get("buy_fee" if side == "buy" else "sell_fee", 0))
        tax_rate = float(config.get("stamp_tax", 0)) if side == "sell" else 0.0
        return {"fee": amount * fee_rate, "tax": amount * tax_rate}

    def execute_order(
        self,
        backtest_id: str,
        trade_date: str,
        ts_code: str,
        side: str,
        shares: float,
        price_df: pd.DataFrame,
        config: dict,
    ) -> dict[str, Any]:
        if shares < 0:
            raise ValueError("Order shares must not be negative.")
        decision = self._can_trade(ts_code, trade_date, price_df, side)
        if not decision.can_trade or shares == 0:
            return _trade_record(backtest_id, trade_date, ts_code, side, None, shares, 0.0, 0.0, 0.0, 0.0, decision.reason)
        price = self.get_execution_price(ts_code, trade_date, price_df, side, config)
        amount = price * shares
        costs = self.calculate_transaction_cost(amount, side, config)
        return _trade_record(
            backtest_id,
            trade_date,
            ts_code,
            side,
            price,
            shares,
            amount,
            costs["fee"],
            costs["tax"],
            amount * float(config.get("slippage", 0)),
            "filled",
        )

    def _can_trade(self, ts_code: str, trade_date: str, price_df: pd.DataFrame, side: str) -> ExecutionDecision:
        try:
            row = self._row(ts_code, trade_date, price_df)
        except ValueError as exc:
            return ExecutionDecision(False, str(exc))
        if "is_suspended" in row.index and bool(int(row.get("is_suspended") or 0)):
            return ExecutionDecision(False, "suspended")
        open_price = pd.to_numeric(pd.Series([row.get("open")]), errors="coerce").iloc[0]
        if pd.isna(open_price) or open_price <= 0:
            return ExecutionDecision(False, "missing_or_invalid_open_price")
        # TODO: handle limit-up buy blocks and limit-down sell blocks when reliable fields are available.
        _ = side
        return ExecutionDecision(True, "tradable")

    @staticmethod
    def _row(ts_code: str, trade_date: str, price_df: pd.DataFrame) -> pd.Series:
        require_columns(price_df, ["ts_code", "trade_date", "open"], "price_df")
        data = price_df.copy()
        data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
        row = data.loc[(data["ts_code"].astype(str) == str(ts_code)) & (data["trade_date"] == _date_text(trade_date))]
        if row.empty:
            raise ValueError("missing_price_data")
        return row.iloc[-1]


def check_execution_constraints(is_suspended: bool, price: float | None, action: str, limit_status: str | None = None) -> ExecutionDecision:
    if is_suspended:
        return ExecutionDecision(False, "suspended")
    if price is None or price <= 0:
        return ExecutionDecision(False, "missing_or_invalid_price")
    _ = action, limit_status
    return ExecutionDecision(True, "tradable")


def _trade_record(backtest_id, trade_date, ts_code, side, price, shares, amount, fee, tax, slippage, reason):
    return {
        "backtest_id": backtest_id,
        "trade_date": _date_text(trade_date),
        "ts_code": ts_code,
        "action": side,
        "price": price,
        "shares": shares,
        "amount": amount,
        "fee": fee,
        "tax": tax,
        "slippage": slippage,
        "reason": reason,
    }


def _date_text(value: str) -> str:
    return str(value).replace("-", "")[:8]
