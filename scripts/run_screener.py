from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.screening_service import ScreeningService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run configured stock screening.")
    parser.add_argument("--trade-date", required=True, help="Trade date, e.g. 20240131.")
    parser.add_argument("--top-n", type=int, default=20)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        result = ScreeningService().run(args.trade_date, top_n=args.top_n)
        print(f"run_id: {result['run_id']}")
        print(f"trade_date: {result['trade_date']}")
        print(f"eligible_count: {result['eligible_count']}")
        print(f"selected_count: {result['selected_count']}")
        display = result["results"].head(args.top_n).copy()
        display["key_strengths"] = display["reason_json"].map(lambda value: ",".join(json.loads(value).get("key_strengths", [])))
        display["key_risks"] = display["risk_json"].map(lambda value: ",".join(json.loads(value).get("key_risks", [])))
        columns = [
            "ts_code",
            "name",
            "total_score",
            "fundamental_score",
            "valuation_score",
            "trend_score",
            "risk_score",
            "key_strengths",
            "key_risks",
        ]
        print(display[[column for column in columns if column in display.columns]].to_string(index=False))
        return 0
    except Exception as exc:
        print(f"Screening failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
