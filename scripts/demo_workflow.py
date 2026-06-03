from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from data.database import initialize_database
from services.backtest_service import BacktestService
from services.data_update_service import DataUpdateService
from services.screening_service import ScreeningService


DEFAULT_TRADE_DATE = "20240131"
DEFAULT_START_DATE = "20231001"
DEFAULT_END_DATE = "20240131"
DEFAULT_TOP_N = 2


def run_demo_workflow() -> dict:
    db_path = initialize_database()
    data_summary = DataUpdateService().update(mode="sample")
    screening = ScreeningService().run(DEFAULT_TRADE_DATE, top_n=DEFAULT_TOP_N)
    backtest = BacktestService().run(DEFAULT_START_DATE, DEFAULT_END_DATE, top_n=DEFAULT_TOP_N)
    return {
        "database_path": str(db_path),
        "data_summary": data_summary,
        "screening": {
            "run_id": screening["run_id"],
            "trade_date": screening["trade_date"],
            "eligible_count": screening["eligible_count"],
            "selected_count": screening["selected_count"],
        },
        "backtest": {
            "backtest_id": backtest["backtest_id"],
            "start_date": backtest["start_date"],
            "end_date": backtest["end_date"],
            "metrics": backtest["metrics"],
            "trade_count": len(backtest["trades"]),
        },
    }


def main() -> int:
    try:
        result = run_demo_workflow()
        print("Demo workflow completed.")
        print(f"database_path: {result['database_path']}")
        print(f"screening_run_id: {result['screening']['run_id']}")
        print(f"eligible_count: {result['screening']['eligible_count']}")
        print(f"selected_count: {result['screening']['selected_count']}")
        print(f"backtest_id: {result['backtest']['backtest_id']}")
        for key, value in result["backtest"]["metrics"].items():
            print(f"{key}: {value:.6f}")
        print(f"trade_count: {result['backtest']['trade_count']}")
        print("Next: .venv\\Scripts\\python.exe -m streamlit run ui/app.py")
        print("风险提示：历史回测不代表未来收益。")
        return 0
    except Exception as exc:
        print(f"Demo workflow failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
