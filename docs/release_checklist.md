# Release Checklist

Use this checklist before handing over v0.1 MVP.

## 1. 环境安装检查

- [ ] Python version is 3.11 or newer.
- [ ] Project virtual environment `.venv` is created.
- [ ] Dependencies are installed with `pip install -r requirements.txt`.

## 2. .env 配置检查

- [ ] `.env.example` exists.
- [ ] `.env` can be created from `.env.example`.
- [ ] `APP_MODE=sample` is available for demo mode.
- [ ] No real token is committed.

## 3. sample data 导入检查

- [ ] `sample_data/` contains all required CSV files.
- [ ] `python scripts/update_data.py --mode sample` succeeds.

## 4. 数据库初始化检查

- [ ] `python scripts/init_db.py` succeeds.
- [ ] SQLite database is created locally.
- [ ] Core tables exist.

## 5. 筛选脚本检查

- [ ] `python scripts/run_screener.py --trade-date 20240131 --top-n 2` succeeds.
- [ ] Output includes run id, eligible count, selected count, scores, key strengths, and key risks.

## 6. 回测脚本检查

- [ ] `python scripts/run_backtest.py --start-date 20231001 --end-date 20240131 --top-n 2` succeeds.
- [ ] Output includes metrics and risk notice.

## 7. Streamlit 页面检查

- [ ] `python -m streamlit run ui/app.py` starts.
- [ ] Home page loads.
- [ ] Data management page shows table counts.
- [ ] Screener page runs sample screening.
- [ ] Stock detail page can show `600519.SH` or `000001.SZ`.
- [ ] Backtest page can run the sample backtest.

## 8. pytest 检查

- [ ] `python -m pytest` passes.

## 9. health_check 检查

- [ ] `python scripts/health_check.py` exits with code 0.
- [ ] No FAIL items.

## 10. demo_workflow 检查

- [ ] `python scripts/demo_workflow.py` exits with code 0.
- [ ] Output includes screening and backtest summaries.

## 11. 风险提示检查

- [ ] README includes disclaimer.
- [ ] CLI output includes historical backtest notice.
- [ ] Streamlit pages show risk notice.

## 12. 禁用投资建议表达检查

- [ ] UI text does not contain investment-advice expressions.
- [ ] Structured explanations pass safety validation.
- [ ] CLI output does not contain investment-advice expressions.

## 13. 已知限制确认

- [ ] `docs/known_limitations.md` is present.
- [ ] Sample data limitations are documented.
- [ ] Backtest model limitations are documented.

## 14. 真实数据尚未验证确认

- [ ] v0.1 is accepted as sample/demo MVP.
- [ ] Real Tushare data mode is not claimed as validated.
- [ ] v0.2 should focus on real data adaptation.
