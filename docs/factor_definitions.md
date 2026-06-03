# Factor Definitions

All implemented factor functions are pure calculation helpers. They accept pandas DataFrames and do not read or write databases, call external data sources, or render UI.

## roe

- factor_name: roe
- category: fundamental
- input_fields: financial_indicators.roe, financial_indicators.announcement_date, financial_indicators.report_period
- calculation: use the latest row per stock where announcement_date <= trade_date
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## revenue_growth

- factor_name: revenue_growth
- category: fundamental
- input_fields: financial_indicators.revenue_growth
- calculation: latest available announced value per stock
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## profit_growth

- factor_name: profit_growth
- category: fundamental
- input_fields: financial_indicators.profit_growth
- calculation: latest available announced value per stock
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## gross_margin

- factor_name: gross_margin
- category: fundamental
- input_fields: financial_indicators.gross_margin
- calculation: latest available announced value per stock
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## net_margin

- factor_name: net_margin
- category: fundamental
- input_fields: financial_indicators.net_margin
- calculation: latest available announced value per stock
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## debt_to_assets

- factor_name: debt_to_assets
- category: fundamental
- input_fields: financial_indicators.debt_to_assets
- calculation: latest available announced value per stock
- direction: lower_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## operating_cash_flow

- factor_name: operating_cash_flow
- category: fundamental
- input_fields: financial_indicators.operating_cash_flow
- calculation: latest available announced value per stock
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in fundamental module yet
- used_in_score: true
- used_in_explanation: true

## goodwill_to_assets

- factor_name: goodwill_to_assets
- category: fundamental
- input_fields: financial_indicators.goodwill, total_assets (not available yet)
- calculation: currently returns NaN; TODO once total_assets is available
- direction: lower_is_better
- missing_value_policy: preserve NaN
- outlier_policy: not applicable yet
- used_in_score: false
- used_in_explanation: false

## pe

- factor_name: pe
- category: valuation
- input_fields: daily_basic.pe
- calculation: numeric PE value
- direction: lower_is_better, but negative PE is abnormal
- missing_value_policy: preserve NaN
- outlier_policy: used for ranking through winsorized positive PE only
- used_in_score: true
- used_in_explanation: true

## pb

- factor_name: pb
- category: valuation
- input_fields: daily_basic.pb
- calculation: numeric PB value
- direction: lower_is_better
- missing_value_policy: preserve NaN
- outlier_policy: used for ranking through winsorized positive PB only
- used_in_score: true
- used_in_explanation: true

## ps

- factor_name: ps
- category: valuation
- input_fields: daily_basic.ps
- calculation: numeric PS value
- direction: lower_is_better
- missing_value_policy: preserve NaN
- outlier_policy: used for ranking through winsorized positive PS only
- used_in_score: true
- used_in_explanation: true

## dv_ratio

- factor_name: dv_ratio
- category: valuation
- input_fields: daily_basic.dv_ratio
- calculation: numeric dividend ratio value
- direction: higher_is_better
- missing_value_policy: preserve NaN
- outlier_policy: no clipping in raw value
- used_in_score: true
- used_in_explanation: true

## pe_percentile

- factor_name: pe_percentile
- category: valuation
- input_fields: daily_basic.pe
- calculation: per trade_date percentile rank on positive winsorized PE; lower PE maps to higher percentile score
- direction: higher_is_better
- missing_value_policy: negative or missing PE returns NaN
- outlier_policy: winsorize at 1% and 99% before ranking
- used_in_score: true
- used_in_explanation: true

## pb_percentile

- factor_name: pb_percentile
- category: valuation
- input_fields: daily_basic.pb
- calculation: per trade_date percentile rank on positive winsorized PB; lower PB maps to higher percentile score
- direction: higher_is_better
- missing_value_policy: missing or non-positive PB returns NaN
- outlier_policy: winsorize at 1% and 99% before ranking
- used_in_score: true
- used_in_explanation: true

## ps_percentile

- factor_name: ps_percentile
- category: valuation
- input_fields: daily_basic.ps
- calculation: per trade_date percentile rank on positive winsorized PS; lower PS maps to higher percentile score
- direction: higher_is_better
- missing_value_policy: missing or non-positive PS returns NaN
- outlier_policy: winsorize at 1% and 99% before ranking
- used_in_score: true
- used_in_explanation: true

## industry_pe_percentile

- factor_name: industry_pe_percentile
- category: valuation
- input_fields: daily_basic.pe, stocks.industry
- calculation: per trade_date and industry percentile rank on positive winsorized PE
- direction: higher_is_better
- missing_value_policy: returns NaN when industry is unavailable or PE is invalid
- outlier_policy: winsorize at 1% and 99% before ranking
- used_in_score: true
- used_in_explanation: true

## industry_pb_percentile

- factor_name: industry_pb_percentile
- category: valuation
- input_fields: daily_basic.pb, stocks.industry
- calculation: per trade_date and industry percentile rank on positive winsorized PB
- direction: higher_is_better
- missing_value_policy: returns NaN when industry is unavailable or PB is invalid
- outlier_policy: winsorize at 1% and 99% before ranking
- used_in_score: true
- used_in_explanation: true

## ma_20 / ma_60 / ma_120

- factor_name: ma_20, ma_60, ma_120
- category: technical
- input_fields: daily_prices.close
- calculation: per-stock rolling mean of close over the window
- direction: used as reference
- missing_value_policy: returns NaN until enough history exists
- outlier_policy: no clipping in technical module
- used_in_score: false
- used_in_explanation: true

## close_above_ma20 / close_above_ma60 / close_above_ma120

- factor_name: close_above_ma20, close_above_ma60, close_above_ma120
- category: technical
- input_fields: daily_prices.close
- calculation: close > matching moving average
- direction: higher_is_better
- missing_value_policy: returns NaN until moving average exists
- outlier_policy: no clipping in technical module
- used_in_score: true
- used_in_explanation: true

## momentum_60 / momentum_120

- factor_name: momentum_60, momentum_120
- category: technical
- input_fields: daily_prices.close
- calculation: close / close.shift(window) - 1, grouped by ts_code
- direction: higher_is_better
- missing_value_policy: returns NaN until enough history exists
- outlier_policy: no clipping in technical module
- used_in_score: true
- used_in_explanation: true

## relative_strength_60

- factor_name: relative_strength_60
- category: technical
- input_fields: stock daily returns, benchmark daily returns
- calculation: rolling 60-day compounded stock return minus benchmark return
- direction: higher_is_better
- missing_value_policy: returns NaN when benchmark data or enough history is unavailable
- outlier_policy: no clipping in technical module
- used_in_score: true
- used_in_explanation: true

## volatility_60 / volatility_120

- factor_name: volatility_60, volatility_120
- category: risk
- input_fields: daily_prices.close
- calculation: per-stock rolling standard deviation of daily returns
- direction: lower_is_better
- missing_value_policy: returns NaN until enough return history exists
- outlier_policy: no clipping in risk module
- used_in_score: true
- used_in_explanation: true

## max_drawdown_120

- factor_name: max_drawdown_120
- category: risk
- input_fields: daily_prices.close
- calculation: rolling 120-day minimum drawdown from running high
- direction: higher_is_better when closer to zero; larger drawdown magnitude is worse
- missing_value_policy: returns NaN until enough history exists
- outlier_policy: no clipping in risk module
- used_in_score: true
- used_in_explanation: true

## avg_amount_20

- factor_name: avg_amount_20
- category: risk
- input_fields: daily_prices.amount
- calculation: per-stock rolling 20-day average amount
- direction: higher_is_better
- missing_value_policy: returns NaN until enough history exists
- outlier_policy: no clipping in risk module
- used_in_score: true
- used_in_explanation: true

## low_liquidity_flag

- factor_name: low_liquidity_flag
- category: risk
- input_fields: daily_prices.amount, configured amount_threshold
- calculation: avg_amount_20 < amount_threshold
- direction: lower_is_better
- missing_value_policy: returns NaN until avg_amount_20 exists
- outlier_policy: no clipping in risk module
- used_in_score: true
- used_in_explanation: true

## missing_factor_ratio

- factor_name: missing_factor_ratio
- category: risk
- input_fields: factor_values.factor_value
- calculation: per stock/date ratio of missing factor_value rows
- direction: lower_is_better
- missing_value_policy: missing values are the numerator
- outlier_policy: bounded to 0-1 by construction
- used_in_score: true
- used_in_explanation: true
