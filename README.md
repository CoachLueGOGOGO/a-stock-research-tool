# A Stock Research Tool

## 1. 项目简介

这是一个本地运行的 A 股研究辅助 MVP，用于 sample/真实数据导入、股票池过滤、因子评分、结构化解释、历史回测和 Streamlit 页面展示。

## 2. 产品定位

本工具面向个人投资研究流程，帮助用户整理数据、复核规则、查看排序结果和验证历史区间表现。它不是荐股软件，也不是自动交易系统。

## 3. 免责声明

本工具仅用于投资研究辅助，不构成任何投资建议。历史回测不代表未来收益。本工具不提供买卖建议，不承诺收益，不做自动交易，不接券商交易接口。sample 数据仅用于功能演示。

## 4. 功能清单

- SQLite 本地数据库初始化
- sample data demo 模式
- Tushare/AKShare adapter 预留
- 数据清洗、warning、更新日志
- 股票池过滤
- 基本面、估值、趋势、风险因子
- 四类评分和综合评分
- 结构化解释 `reason_json` / `risk_json`
- 月度调仓回测
- Streamlit MVP 页面
- pytest 测试、健康检查、一键 demo 验收脚本

## 5. 项目结构

```text
a_stock_research_tool/
  config/          配置读取和策略配置
  data/            数据源、清洗、SQLite
  factor/          因子计算
  screener/        股票池过滤
  scoring/         归一化和评分
  explanation/     结构化解释和禁用表达检查
  backtest/        交易日历、成交、组合、指标、回测引擎
  services/        UI/CLI 调用的服务层
  ui/              Streamlit 页面
  scripts/         CLI、demo、health check
  sample_data/     演示数据
  docs/            设计、假设、合规和路线图
  tests/           自动化测试
```

## 6. 环境要求

- Python 3.11+
- Windows 建议使用项目内 `.venv`

## 7. 安装步骤

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

可选真实数据依赖：

```powershell
.venv\Scripts\python.exe -m pip install tushare
.venv\Scripts\python.exe -m pip install akshare
```

## 8. 配置 .env

```powershell
copy .env.example .env
```

主要字段：

```text
TUSHARE_TOKEN=
DB_PATH=data/a_stock_research.db
STRATEGY_CONFIG_PATH=config/strategy_config.yaml
APP_MODE=sample
```

`APP_MODE=sample` 用于 demo；`APP_MODE=real` 用于真实数据。没有 `TUSHARE_TOKEN` 仍可运行 sample 模式。

## 9. Demo/sample 模式完整流程

```powershell
.venv\Scripts\python.exe scripts/demo_workflow.py
```

等价手动流程：

```powershell
.venv\Scripts\python.exe scripts/init_db.py
.venv\Scripts\python.exe scripts/update_data.py --mode sample
.venv\Scripts\python.exe scripts/run_screener.py --trade-date 20240131 --top-n 2
.venv\Scripts\python.exe scripts/run_backtest.py --start-date 20231001 --end-date 20240131 --top-n 2
```

## 10. 真实数据模式说明

真实数据模式优先使用 Tushare Pro。需要配置 `TUSHARE_TOKEN` 并安装可选依赖 `tushare`。不同 token 权限可能导致字段或接口不可用，后续需要按真实权限做适配。

## 11. 如何初始化数据库

```powershell
.venv\Scripts\python.exe scripts/init_db.py
```

## 12. 如何导入 sample data

```powershell
.venv\Scripts\python.exe scripts/update_data.py --mode sample
```

## 13. 如何运行筛选

```powershell
.venv\Scripts\python.exe scripts/run_screener.py --trade-date 20240131 --top-n 2
```

输出包含 `run_id`、合格股票数量、入选数量、四类分数、综合分、关键优势因子和关键风险因子。评分只是研究排序依据，不构成投资建议。

## 14. 如何运行回测

```powershell
.venv\Scripts\python.exe scripts/run_backtest.py --start-date 20231001 --end-date 20240131 --top-n 2
```

回测会保存结果、交易和持仓。历史回测不代表未来收益。

## 15. 如何启动 Streamlit

```powershell
.venv\Scripts\python.exe -m streamlit run ui/app.py
```

打开浏览器访问控制台显示的本地 URL，通常是 `http://127.0.0.1:8501`。终端窗口需要保持运行。

## 16. 如何运行测试

```powershell
.venv\Scripts\python.exe -m pytest
```

测试默认使用 sample data，不依赖 Tushare token。

## 17. 数据表说明

核心表见 [docs/data_dictionary.md](docs/data_dictionary.md)，包括股票基础信息、交易日历、行情、财务、筛选运行、筛选结果、回测结果、交易、持仓、基准价格、更新日志和 warning。

## 18. 因子说明

因子定义见 [docs/factor_definitions.md](docs/factor_definitions.md)。已实现基本面、估值、趋势、风险四类基础因子。

## 19. 评分说明

评分权重来自 [config/strategy_config.yaml](config/strategy_config.yaml)。系统输出基本面、估值、趋势、风险四类分数和综合分。风险类因子遵循“风险越低分越高”。

## 20. 解释生成说明

解释生成输出结构化 JSON：

- `reason_json`: `why_included`、`key_strengths`、`data_quality`、`disclaimer`
- `risk_json`: `need_attention`、`key_risks`、`data_quality`、`disclaimer`

解释只基于已有因子值、分数和规则，不调用 LLM，不编造原因，不生成投资建议。

## 21. 回测假设

回测假设见 [docs/backtest_assumptions.md](docs/backtest_assumptions.md)。MVP 使用月末筛选、下一交易日开盘调仓、固定滑点、手续费和印花税。

## 22. 常见问题

`TUSHARE_TOKEN is not configured`：使用了真实数据模式但未配置 token。可改用 sample 模式。

数据库为空：先运行 `scripts/init_db.py` 和 `scripts/update_data.py --mode sample`。

Streamlit 页面打不开：确认运行 Streamlit 的终端仍在，且访问控制台显示的 URL。

回测结果为空：确认 sample data 已导入，使用演示区间 `20231001` 到 `20240131`。

## 23. 已知限制

详见 [docs/known_limitations.md](docs/known_limitations.md)。重点限制包括 sample 数据仅演示、真实数据权限差异、回测成交模型简化、短区间年化指标不稳定、UI 为 MVP。

## 24. 后续路线图

详见 [docs/roadmap.md](docs/roadmap.md)。路线图不规划自动交易和荐股功能。
