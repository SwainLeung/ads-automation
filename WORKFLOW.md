---
version: "1.0.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Ads Automation I/O Workflow

## 1. 运行边界

系统默认 `DRY_RUN`：读取报表、生成建议、通过护栏、写入审计和可视化产物；不直接修改 Amazon Ads 账户。`LIVE` 仍被程序拒绝，直到接入经过审查的执行器和显式审批流程。

## 2. 输入（Input）

所有运行数据位于 `input/`，编码为 UTF-8 CSV：

| 文件 | 必填字段 | 用途 |
|---|---|---|
| `advertised_product.csv` | `date,campaign,sku,impression,click,spend,sales,order` | SKU / 活动的效果、R01/R02/R03/R05 |
| `search_term.csv` | 上述指标 + `search_term,targeting,match_type` | 词级 R04、R06-R08、R11 |
| `placement.csv` | `date,campaign,placement,impression,click,spend,sales,order` | R12；缺失超过 10% 日期时自动跳过 |
| `inventory.csv` | `sku,status,available,days_of_supply,units_shipped_t30,price,snapshot_date` | R10 库存熔断与目标 CPC |
| `config/settings.json` | 从示例复制后填写 | 目标、护栏、品牌词保护、预算上限 |

输入验证会检查必需文件、必需列及日期格式。报表金额默认以美元小数读取；文件名含 `cents` 时，`spend` / `sales` 自动换算为美元。

## 3. 核心处理（Process）

```text
CSV reports + settings.json
          │
          ▼
scripts/run_daily.ps1
          │  (Python: src/ads_automation/main.py)
          ├─ Validate: 字段、日期、T-7 可用窗口
          ├─ Compute: 加权 CTR/CVR/ACOS、库存 DOS
          ├─ Plan: R10 → R04/R03/R11 → R05/R02/R12 → R06-R08
          ├─ Guard: 调价 ≤15%、活动操作 ≤2、品牌词与总操作数保护
          └─ Persist: actions / audit / validation / daily report
          │
          ▼
scripts/export_dashboard.py
          │
          ▼
独立 HTML 决策中心 + 对应 JSON 快照
```

决策窗口永远截至 `today - 7 days`，避免 7 天归因未结算导致误杀。比率在每个聚合层级均按 `sum(numerator) / sum(denominator)` 计算。

## 4. 输出（Output）

每日运行生成 `output/<YYYY-MM-DD>/`：

| 文件 | 内容 | 下游用途 |
|---|---|---|
| `actions.json` | 结构化 action、证据、护栏、幂等键 | 人工审批 / 将来 API 执行器 |
| `audit.jsonl` | 每行动作的审计流 | 归档、排查、去重 |
| `validation.json` | 数据窗口、行数、数据告警 | 数据质量复核 |
| `daily_report.md` | 人读日报 | 每日运营复盘 |
| `agent_decision_center.html` | 内嵌数据的独立看板 | 运营审核 |
| `agent_decision_center.json` | 看板数据快照 | BI / 二次集成 |
| `operation_plan`（看板 JSON 内） | 数据门禁 → P0 → P1 → P2 → 审批的编排批次 | 运营审核与后续执行器 |

## 5. 操作命令

```powershell
# 1) 第一次：从模板创建真实配置
Copy-Item config/settings.example.json config/settings.json

# 2) 生成某日决策计划
./scripts/run_daily.ps1 -Today 2026-11-04

# 3) 导出最新成功运行的独立 HTML
py -3.14 scripts/export_dashboard.py --output-root output

# 或指定某次运行
py -3.14 scripts/export_dashboard.py --run output/2026-11-04

# 4) 生成 R09 分时投放计划（不执行 API）
./scripts/run_schedule.ps1 -Event restore -Campaign 'SP-Auto-01','SP-Exact-01'
./scripts/run_schedule.ps1 -Event scale -Campaign 'SP-Auto-01','SP-Exact-01'

# 5) 验证
./scripts/verify.ps1
```

## 6. 人工审批 / 外部执行接口

操作审批应以 `actions.json` 的 `idempotency_key` 为唯一键，已执行键必须跳过。以下类型必须人工审批：`CREATE_*`、品牌词否定、日预算变更超过 20%、新广告活动。未来 API 执行器只能消费 `status=PENDING_REVIEW` 或批准后的动作，并必须将执行结果回写为独立审计事件；不得覆盖原始计划文件。

## 7. 虚拟演示

`demo/` 与真实 `input/` 完全隔离，所有 SKU、活动、搜索词和指标均为虚构数据。运行 `./scripts/run_demo.ps1` 会生成 `demo/operation_dashboard_demo.html`，用于展示数据门禁、P0/P1/P2、人工审批和阻止执行五类操作批次。
