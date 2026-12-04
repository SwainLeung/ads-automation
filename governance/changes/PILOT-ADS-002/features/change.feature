# language: zh-CN
功能: 资金类配置安全

  @req:REQ-001 @test:test_plan_rejects_non_positive_budget_cap
  场景: 预算上限为 0 时拒绝规划
    假如 budget_cap=0
    当 调用 plan
    那么 抛出 ValueError

  @req:REQ-002 @test:test_plan_rejects_non_positive_max_daily_actions
  场景: 每日动作数为 0 时拒绝规划
    假如 max_daily_actions=0
    当 调用 plan
    那么 抛出 ValueError
