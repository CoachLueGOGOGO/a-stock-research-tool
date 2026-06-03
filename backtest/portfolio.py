from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from backtest.execution import ExecutionModel


@dataclass
class Portfolio:
    backtest_id: str
    initial_cash: float = 1_000_000.0
    cash: float = field(init=False)
    positions: dict[str, float] = field(default_factory=dict)
    trades: list[dict] = field(default_factory=list)
    position_snapshots: list[dict] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.cash = float(self.initial_cash)

    def total_asset(self, trade_date: str, price_df: pd.DataFrame) -> float:
        return self.cash + self._market_values(trade_date, price_df)["market_value"].sum()

    def target_equal_weights(self, ts_codes: list[str]) -> dict[str, float]:
        if not ts_codes:
            return {}
        weight = 1 / len(ts_codes)
        return {code: weight for code in ts_codes}

    def rebalance(
        self,
        trade_date: str,
        target_weights: dict[str, float],
        price_df: pd.DataFrame,
        execution_model: ExecutionModel,
        cost_config: dict,
    ) -> None:
        total_asset = self.total_asset(trade_date, price_df)
        current_values = self._market_values(trade_date, price_df).set_index("ts_code")["market_value"].to_dict()
        target_values = {code: total_asset * weight for code, weight in target_weights.items()}
        all_codes = sorted(set(self.positions) | set(target_weights))

        # Sell first to free cash.
        for code in all_codes:
            current_value = float(current_values.get(code, 0.0))
            target_value = float(target_values.get(code, 0.0))
            diff = target_value - current_value
            if diff < -1e-8:
                shares_to_sell = min(self.positions.get(code, 0.0), abs(diff) / max(self._open_price(code, trade_date, price_df), 1e-9))
                trade = execution_model.execute_order(self.backtest_id, trade_date, code, "sell", shares_to_sell, price_df, cost_config)
                self.trades.append(trade)
                if trade["reason"] == "filled":
                    self.positions[code] = max(0.0, self.positions.get(code, 0.0) - shares_to_sell)
                    self.cash += trade["amount"] - trade["fee"] - trade["tax"]

        buy_orders = []
        for code in all_codes:
            current_value = float(self._market_values(trade_date, price_df).set_index("ts_code")["market_value"].to_dict().get(code, 0.0))
            target_value = float(target_values.get(code, 0.0))
            diff = target_value - current_value
            if diff > 1e-8:
                buy_orders.append((code, diff))
        total_buy = sum(value for _, value in buy_orders)
        scale = min(1.0, self.cash / total_buy) if total_buy > 0 else 1.0
        for code, value in buy_orders:
            budget = value * scale
            price = self._open_price(code, trade_date, price_df)
            shares = budget / price if price > 0 else 0.0
            trade = execution_model.execute_order(self.backtest_id, trade_date, code, "buy", shares, price_df, cost_config)
            self.trades.append(trade)
            if trade["reason"] == "filled":
                total_cost = trade["amount"] + trade["fee"]
                if total_cost > self.cash and total_cost > 0:
                    ratio = self.cash / total_cost
                    shares *= ratio
                    trade = execution_model.execute_order(self.backtest_id, trade_date, code, "buy", shares, price_df, cost_config)
                    self.trades[-1] = trade
                    total_cost = trade["amount"] + trade["fee"]
                self.positions[code] = self.positions.get(code, 0.0) + shares
                self.cash = max(0.0, self.cash - total_cost)
        self.record_positions(trade_date, price_df)

    def record_positions(self, trade_date: str, price_df: pd.DataFrame) -> None:
        market_values = self._market_values(trade_date, price_df)
        total = self.cash + market_values["market_value"].sum()
        for _, row in market_values.iterrows():
            self.position_snapshots.append(
                {
                    "backtest_id": self.backtest_id,
                    "trade_date": str(trade_date).replace("-", "")[:8],
                    "ts_code": row["ts_code"],
                    "weight": float(row["market_value"] / total) if total else 0.0,
                    "shares": float(row["shares"]),
                    "market_value": float(row["market_value"]),
                }
            )

    def _market_values(self, trade_date: str, price_df: pd.DataFrame) -> pd.DataFrame:
        rows = []
        for code, shares in self.positions.items():
            if shares <= 0:
                continue
            price = self._open_price(code, trade_date, price_df, missing_ok=True)
            rows.append({"ts_code": code, "shares": shares, "market_value": shares * price})
        return pd.DataFrame(rows, columns=["ts_code", "shares", "market_value"])

    @staticmethod
    def _open_price(ts_code: str, trade_date: str, price_df: pd.DataFrame, missing_ok: bool = False) -> float:
        data = price_df.copy()
        data["trade_date"] = data["trade_date"].astype(str).str.replace("-", "", regex=False)
        row = data.loc[(data["ts_code"].astype(str) == str(ts_code)) & (data["trade_date"] == str(trade_date).replace("-", "")[:8])]
        if row.empty:
            return 0.0 if missing_ok else 0.0
        value = pd.to_numeric(pd.Series([row.iloc[-1]["open"]]), errors="coerce").iloc[0]
        return 0.0 if pd.isna(value) else float(value)
