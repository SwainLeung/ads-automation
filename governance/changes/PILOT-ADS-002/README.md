# PILOT-ADS-002 · 资金类配置安全（T2）

- 分级：T2（money 信号）
- RED：06:49:09Z，13 tests 2 failures（配置未校验）
- GREEN：06:49:17Z，13 tests OK
- 变异：3/3 killed（score 1.0），见 `evidence/mutation.json`
- 规则：budget_cap / account_daily_budget / max_daily_actions > 0；default_price >= 0
