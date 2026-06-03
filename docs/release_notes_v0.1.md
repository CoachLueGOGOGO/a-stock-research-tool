# Release Notes v0.1

## 1. v0.1 功能清单

- Local SQLite database
- sample data demo mode
- Data update logs and warnings
- Stock pool filtering
- Factor calculation
- Four-category scoring
- Structured explanations
- Monthly rebalance backtest
- Streamlit MVP pages
- Health check and demo workflow scripts
- pytest test suite

## 2. 已完成模块

- `data/`: database, sample loader, cleaner, data source adapters
- `factor/`: fundamental, valuation, technical, risk factors
- `screener/`: filters and stock pool builder
- `scoring/`: normalization and score calculator
- `explanation/`: structured explanation and safety check
- `backtest/`: calendar, execution, portfolio, metrics, engine
- `services/`: data update, screening, detail, backtest services
- `ui/`: Streamlit MVP pages
- `scripts/`: CLI, demo workflow, health check

## 3. demo 模式运行方式

```powershell
.venv\Scripts\python.exe scripts/demo_workflow.py
```

Manual commands:

```powershell
.venv\Scripts\python.exe scripts/init_db.py
.venv\Scripts\python.exe scripts/update_data.py --mode sample
.venv\Scripts\python.exe scripts/run_screener.py --trade-date 20240131 --top-n 2
.venv\Scripts\python.exe scripts/run_backtest.py --start-date 20231001 --end-date 20240131 --top-n 2
```

## 4. 当前测试结果

Latest verification:

```text
93 passed
```

## 5. 当前健康检查结果

Latest verification:

```text
PASS=19 WARN=1 FAIL=0
```

The WARN is expected when `.env` has not been created.

## 6. 已知限制

- sample data is only for demo and test.
- Real Tushare data mode has not been fully validated.
- Backtest execution model is simplified.
- Limit-up, limit-down, partial fills, and market impact are not modeled.
- Short-period annualized metrics may be unstable.
- UI is MVP-level.

See `docs/known_limitations.md`.

## 7. 不属于 v0.1 的内容

- Automatic trading
- Broker integration
- Real account access
- Personalized investment advice
- Return guarantee
- Full real-data production validation

## 8. 后续 v0.2 建议

Focus on real Tushare data adaptation:

- Field mapping validation
- API permission handling
- Pagination and rate limits
- Real data quality checks
- More robust update ranges
