from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.data_update_service import DataUpdateService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Update local A-share research data.")
    parser.add_argument("--mode", choices=["sample", "tushare", "akshare"], default="sample")
    parser.add_argument("--start-date", default=None, help="Start date, e.g. 20240101.")
    parser.add_argument("--end-date", default=None, help="End date, e.g. 20241231.")
    parser.add_argument("--tables", nargs="*", default=None, help="Optional table list to update.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        service = DataUpdateService()
        summary = service.update(
            mode=args.mode,
            start_date=args.start_date,
            end_date=args.end_date,
            tables=args.tables,
        )
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"Data update failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
