# language: zh-CN
功能: 库存报告唯一性

  @req:REQ-001 @test:test_duplicate_inventory_sku_is_rejected
  场景: 重复库存 SKU 阻止规划
    假如 inventory 中同一个 sku 出现两行
    当 调用 validate
    那么 返回包含 duplicate 的错误
