# CSV 数据字段

`scripts/score_candidates.py` 使用 UTF-8 CSV。字段名使用英文，数值可带 `%`、`,`。缺失字段不会报错，但会降低置信度。

## 最小字段

- `code`: 股票代码，例如 `300750.SZ`。
- `name`: 股票名称。
- `category`: 细分方向，例如 `PCB`、`光模块`、`IDC电源`。
- `data_date`: 行情数据日期。
- `report_period`: 财报报告期，例如 `2026Q1`。

## 定性字段

- `theme_relevance`: 0-100，主题真实相关度。
- `barrier_score`: 0-100，行业壁垒/稀缺性。
- `catalyst_score`: 0-100，未来 1-3 季度催化强度。
- `institutional_score`: 0-100，机构持仓、调研、估计上修等线索。
- `risk_flags`: 用 `;` 分隔的风险词，例如 `解禁;客户集中;商誉`。

## 增长字段

- `revenue_yoy_latest`: 最新单季度营收同比。
- `revenue_yoy_prev`: 前一季度营收同比。
- `profit_yoy_latest`: 最新单季度归母净利润同比。
- `deducted_profit_yoy_latest`: 最新单季度扣非净利润同比，优先于 `profit_yoy_latest`。
- `deducted_profit_yoy_prev`: 前一季度扣非净利润同比。
- `gross_margin_delta`: 毛利率同比变化，百分点。

## 财务质量字段

- `roe_ttm`: TTM ROE。
- `gross_margin`: 毛利率。
- `net_margin`: 净利率。
- `ocf_to_net_profit_ttm`: 经营现金流/净利润。
- `debt_to_asset`: 资产负债率。
- `current_ratio`: 流动比率。
- `receivables_yoy`: 应收账款同比。
- `inventory_yoy`: 存货同比。

## 估值字段

- `pe_ttm`: TTM PE。
- `pe_percentile_industry`: PE 在同细分行业的历史或横截面分位，0-100。
- `ps_percentile_industry`: PS 分位。
- `pb_percentile_industry`: PB 分位。
- `peg`: PEG。

## 动量字段

- `return_20d`: 20 个交易日涨跌幅。
- `return_60d`: 60 个交易日涨跌幅。
- `return_120d`: 120 个交易日涨跌幅。
- `rel_strength_60d`: 60 日相对强弱，0-100。
- `above_sma20`: 是否站上 20 日均线，`true/false`。
- `above_sma60`: 是否站上 60 日均线，`true/false`。
- `volume_ratio_20d`: 近期成交量相对 20 日均量。
- `rsi14`: 14 日 RSI。

## 风险/剔除字段

- `is_st`: `true/false`。
- `audit_issue`: `true/false`，是否非标审计或重大会计问题。
- `regulatory_risk`: `true/false`，是否重大监管/立案风险。
- `pledge_ratio`: 股权质押比例。
- `unlock_pressure`: 0-100，解禁压力。
- `data_fresh_days`: 数据距当前日期的天数。
