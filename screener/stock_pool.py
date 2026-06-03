from __future__ import annotations

import pandas as pd

from screener.filters import combine_filters


class StockPoolBuilder:
    """Build eligible and excluded stock pools from local data tables."""

    def __init__(self, config: dict) -> None:
        self.config = config

    def build(
        self,
        stocks_df: pd.DataFrame,
        price_df: pd.DataFrame,
        daily_basic_df: pd.DataFrame,
        trade_date: str,
    ) -> dict:
        initial_count = len(stocks_df)
        result = combine_filters(stocks_df, price_df, daily_basic_df, trade_date, self.config)
        excluded = result.excluded.copy()
        if not excluded.empty:
            excluded = excluded.groupby("ts_code", as_index=False)["filter_reason"].agg(lambda values: ",".join(sorted(set(values))))
        reasons = {}
        if not result.excluded.empty:
            reasons = result.excluded["filter_reason"].value_counts().to_dict()
        return {
            "eligible": result.eligible.reset_index(drop=True),
            "excluded": excluded.reset_index(drop=True),
            "summary": {
                "initial_count": initial_count,
                "eligible_count": len(result.eligible),
                "excluded_count": int(excluded["ts_code"].nunique()) if not excluded.empty else 0,
                "reasons": reasons,
            },
        }
