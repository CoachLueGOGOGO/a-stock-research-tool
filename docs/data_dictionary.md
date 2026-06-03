# Data Dictionary

## stocks

- `ts_code`: Tushare 股票代码，主键
- `symbol`: 证券代码
- `name`: 名称
- `exchange`: 交易所
- `list_date`: 上市日期
- `industry`: 行业
- `market`: 市场或板块
- `is_st`: 是否 ST
- `status`: 当前状态
- `updated_at`: 更新时间

## trade_calendar

- `trade_date`: 交易日期，主键
- `is_open`: 是否开市
- `updated_at`: 更新时间

## daily_prices

- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `open`: 开盘价
- `high`: 最高价
- `low`: 最低价
- `close`: 收盘价
- `pre_close`: 前收盘价
- `volume`: 成交量
- `amount`: 成交额
- `adj_type`: 复权类型
- `source`: 数据来源
- `updated_at`: 更新时间

## daily_basic

- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `total_mv`: 总市值
- `circ_mv`: 流通市值
- `turnover_rate`: 换手率
- `pe`: PE
- `pb`: PB
- `ps`: PS
- `dv_ratio`: 股息率
- `source`: 数据来源
- `updated_at`: 更新时间

## financial_indicators

- `ts_code`: 股票代码
- `report_period`: 报告期
- `announcement_date`: 公告日期
- `roe`: ROE
- `revenue_growth`: 营收增长率
- `profit_growth`: 利润增长率
- `gross_margin`: 毛利率
- `net_margin`: 净利率
- `debt_to_assets`: 资产负债率
- `operating_cash_flow`: 经营现金流
- `goodwill`: 商誉
- `source`: 数据来源
- `updated_at`: 更新时间

## factor_values

- `ts_code`: 股票代码
- `trade_date`: 交易日期
- `factor_name`: 因子名称
- `factor_value`: 因子值
- `source`: 数据来源
- `updated_at`: 更新时间

## strategy_runs

- `run_id`: 筛选运行 ID
- `trade_date`: 筛选日期
- `strategy_name`: 策略名称
- `config_json`: 配置快照
- `created_at`: 创建时间

## screening_results

- `run_id`: 筛选运行 ID
- `trade_date`: 筛选日期
- `ts_code`: 股票代码
- `total_score`: 综合分
- `fundamental_score`: 基本面分
- `valuation_score`: 估值分
- `trend_score`: 趋势分
- `risk_score`: 风险分
- `selected`: 是否进入本次 top 结果
- `reason_json`: 结构化入选说明
- `risk_json`: 结构化风险说明
- `created_at`: 创建时间

## backtest_results

- `backtest_id`: 回测 ID
- `strategy_name`: 策略名称
- `start_date`: 开始日期
- `end_date`: 结束日期
- `annual_return`: 年化收益
- `max_drawdown`: 最大回撤
- `sharpe`: 夏普比率
- `win_rate`: 胜率
- `turnover`: 换手率
- `benchmark`: 基准
- `created_at`: 创建时间

## backtest_trades

- `backtest_id`: 回测 ID
- `trade_date`: 交易日期
- `ts_code`: 股票代码
- `action`: 交易方向
- `price`: 成交价格
- `shares`: 数量
- `amount`: 成交金额
- `fee`: 手续费
- `tax`: 印花税
- `slippage`: 滑点成本估算
- `reason`: 成交或失败原因

## backtest_positions

- `backtest_id`: 回测 ID
- `trade_date`: 日期
- `ts_code`: 股票代码
- `weight`: 权重
- `shares`: 持仓数量
- `market_value`: 市值

## benchmark_prices

- `benchmark_code`: 基准代码
- `trade_date`: 交易日期
- `close`: 收盘价
- `source`: 数据来源
- `updated_at`: 更新时间

## data_update_logs

- `task_name`: 更新任务
- `source`: 数据来源
- `start_time`: 开始时间
- `end_time`: 结束时间
- `status`: 状态
- `message`: 消息
- `rows_affected`: 影响行数

## data_warnings

- `table_name`: 表名
- `ts_code`: 股票代码
- `trade_date`: 日期
- `warning_type`: warning 类型
- `message`: 消息
- `source`: 数据来源
- `created_at`: 创建时间
