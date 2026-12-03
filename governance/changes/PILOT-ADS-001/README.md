# PILOT-ADS-001 · 重复库存 SKU 校验

- 分级：T1
- 变更：`validate` 检测 inventory 重复 `sku`，报 `duplicate sku` 错误
- 证据：`evidence/tdd.json`（03:20:43Z RED → 03:20:48Z GREEN）
- 验证：`python -m unittest discover -s tests -v`（9 tests）
