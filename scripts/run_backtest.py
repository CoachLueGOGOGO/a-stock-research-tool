from __future__ import annotations

import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.backtest_service import BacktestService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run historical backtest.")
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--top-n", type=int, default=20)
    parser.add_argument("--initial-cash", type=float, default=1_000_000.0)
    parser.add_argument("--benchmark", default="000300.SH")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = BacktestService().run(args.start_date, args.end_date, args.top_n, args.initial_cash, args.benchmark)
        metrics = result["metrics"]
        print(f"backtest_id: {result['backtest_id']}")
        print(f"start_date: {result['start_date']}")
        print(f"end_date: {result['end_date']}")
        print(f"cumulative_return: {metrics['cumulative_return']:.6f}")
        print(f"annual_return: {metrics['annual_return']:.6f}")
        print(f"max_drawdown: {metrics['max_drawdown']:.6f}")
        print(f"sharpe: {metrics['sharpe']:.6f}")
        print(f"win_rate: {metrics['win_rate']:.6f}")
        print(f"trade_count: {len(result['trades'])}")
        print("风险提示：历史回测不代表未来收益。")
        return 0
    except Exception as exc:
        print(f"Backtest failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
