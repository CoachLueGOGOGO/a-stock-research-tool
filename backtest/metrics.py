from __future__ import annotations

import math

import pandas as pd


def cumulative_return(equity_curve: pd.Series) -> float:
    if equity_curve.empty:
        raise ValueError("equity_curve must not be empty")
    first = float(equity_curve.iloc[0])
    last = float(equity_curve.iloc[-1])
    return last / first - 1 if first else 0.0


def annual_return(equity_curve: pd.Series, periods_per_year: int = 252) -> float:
    if equity_curve.empty:
        raise ValueError("equity_curve must not be empty")
    if len(equity_curve) < 2:
        return 0.0
    total = cumulative_return(equity_curve)
    years = len(equity_curve) / periods_per_year
    return (1 + total) ** (1 / years) - 1 if years > 0 and total > -1 else -1.0


def max_drawdown(equity_curve: pd.Series) -> float:
    if equity_curve.empty:
        raise ValueError("equity_curve must not be empty")
    running_max = equity_curve.cummax()
    drawdown = equity_curve / running_max - 1
    return float(drawdown.min())


def calculate_max_drawdown(equity_curve: list[float]) -> float:
    return max_drawdown(pd.Series(equity_curve, dtype="float64"))


def sharpe_ratio(returns: pd.Series, periods_per_year: int = 252) -> float:
    if returns.empty:
        return 0.0
    returns = pd.to_numeric(returns, errors="coerce").dropna()
    if returns.empty:
        return 0.0
    std = returns.std()
    if pd.isna(std) or std == 0:
        return 0.0
    return float(returns.mean() / std * math.sqrt(periods_per_year))


def win_rate(returns: pd.Series) -> float:
    returns = pd.to_numeric(returns, errors="coerce").dropna()
    if returns.empty:
        return 0.0
    return float((returns > 0).mean())


def monthly_returns(equity_df: pd.DataFrame) -> pd.DataFrame:
    if equity_df.empty:
        return pd.DataFrame(columns=["month", "monthly_return"])
    data = equity_df.copy()
    data["trade_date"] = data["trade_date"].astype(str)
    data["month"] = data["trade_date"].str[:6]
    month_end = data.groupby("month", as_index=False).tail(1)
    month_end["monthly_return"] = month_end["equity"].pct_change().fillna(month_end["equity"] / data["equity"].iloc[0] - 1)
    return month_end[["month", "monthly_return"]].reset_index(drop=True)


def turnover(trades_df: pd.DataFrame, equity_curve: pd.Series) -> float:
    if trades_df.empty or equity_curve.empty:
        return 0.0
    filled = trades_df.loc[trades_df["reason"] == "filled"]
    if filled.empty:
        return 0.0
    avg_equity = float(equity_curve.mean())
    return float(filled["amount"].sum() / avg_equity) if avg_equity else 0.0
