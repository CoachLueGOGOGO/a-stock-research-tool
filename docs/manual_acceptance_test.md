# Manual Acceptance Test

This document describes the manual acceptance process for v0.1 MVP.

## 1. 新建虚拟环境

```powershell
python -m venv .venv
```

## 2. 安装依赖

```powershell
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 3. 初始化数据库

```powershell
.venv\Scripts\python.exe scripts/init_db.py
```

Expected: command exits successfully and prints database path.

## 4. 导入 sample data

```powershell
.venv\Scripts\python.exe scripts/update_data.py --mode sample
```

Expected: command prints table row counts and `status: success`.

## 5. 运行 demo_workflow

```powershell
.venv\Scripts\python.exe scripts/demo_workflow.py
```

Expected: command prints screening summary, backtest summary, and Streamlit next step.

## 6. 运行 health_check

```powershell
.venv\Scripts\python.exe scripts/health_check.py
```

Expected: no FAIL. A WARN about missing `.env` is acceptable in sample mode.

## 7. 运行 pytest

```powershell
.venv\Scripts\python.exe -m pytest
```

Expected: all tests pass.

## 8. 启动 Streamlit

```powershell
.venv\Scripts\python.exe -m streamlit run ui/app.py
```

Expected: local URL is printed, usually `http://127.0.0.1:8501`.

## 9. 数据管理页检查表行数

- Open Data Management page.
- Check `stocks`, `daily_prices`, `daily_basic`, `financial_indicators`, and `benchmark_prices` row counts.
- Check recent update logs and warnings.

## 10. 股票筛选页运行 20240131 筛选

- Open Screener page.
- Enter `20240131`.
- Set `top_n=2`.
- Run screening.
- Confirm scores and key factors are shown.

## 11. 股票详情页查看样例股票

- Open Stock Detail page.
- Query `600519.SH` or `000001.SZ`.
- Confirm basic info, price history, financials, valuation, and latest screening result are shown.

## 12. 回测页运行 sample backtest

- Open Backtest page.
- Start date: `20231001`.
- End date: `20240131`.
- `top_n=2`.
- Run backtest.
- Confirm metrics, equity curve, trades, positions, and monthly returns are shown.

## 13. 检查页面免责声明

Every page should show:

```text
本工具仅用于投资研究辅助，不构成任何投资建议。历史数据和回测结果不代表未来表现。
```

## 14. 检查页面无买卖建议表达

Verify pages do not present investment-advice wording or action instructions.

## 15. 记录验收结果

Record:

- Tester:
- Date:
- Environment:
- Commands passed:
- Streamlit pages checked:
- Issues found:
- Acceptance conclusion:
