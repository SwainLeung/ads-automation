---
version: "1.1.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Amazon SP Ads Automation

> 当前基线：**v1.1.0** · 本地治理已登记 · 默认 `DRY_RUN`

基于《亚马逊 SP 广告自动化投放 Agent》规范的本地规则引擎。默认只生成建议和审计文件（`DRY_RUN`），不会调用 Amazon Ads API。

## 文档入口

| 文件 | 用途 | 何时更新 |
|---|---|---|
| `README.md` | 项目入口、能力边界、运行方式 | 使用方式、输入输出或运行边界变更 |
| `CHANGELOG.md` | 面向使用者的版本变更记录 | 每次版本发布；行为变化先写入 `Unreleased` |
| `CHECKLIST.md` | 运行、交付与待办控制项 | 风险、验证要求或下一步工作变化 |
| `VERSIONING.md` | 版本语义、发布规则和文档同步矩阵 | 版本治理流程变化 |
| `WORKFLOW.md` | 端到端 I/O 与操作序列 | 数据契约、规则顺序或产物变更 |
| `AGENTS.md` | Agent 的权限、SSOT 与验证约束 | 权限、所有权或验证门槛变更 |
| `STATUS.json` | 当前机器可读项目状态 | 每次受治理的项目阶段或验证状态变化 |

版本与发布要求见 [VERSIONING.md](VERSIONING.md)。

## 快速开始

1. 复制 `config/settings.example.json` 为 `config/settings.json`，填入真实目标 ACOS、毛利率、品牌保护词等。
2. 将 CSV 报表放入 `input/`：`advertised_product.csv`、`search_term.csv`、`placement.csv`、`inventory.csv`。可选：`parent_asin.csv`、`asin_info.csv`。
3. 执行：`powershell -ExecutionPolicy Bypass -File scripts/run_daily.ps1`。
4. 在 `output/<run-id>/` 查阅 `actions.json`、`daily_report.md`、`audit.jsonl` 与 `validation.json`。

## 虚拟 Operation Dashboard

无需真实广告数据即可查看完整流程：执行 `./scripts/run_demo.ps1`，然后打开 `demo/operation_dashboard_demo.html`。该目录内的报表、SKU、活动、词和指标均为虚构数据，与真实 `input/` 完全隔离。

## 输入约定

接受 Amazon 导出列名或下划线列名，字段名不区分大小写。金额可使用美元小数或 cents；当列名含 `cents` 时会自动除以 100。最小必填集：

- `advertised_product.csv`: `date,campaign,sku,impression,click,spend,sales,order`
- `search_term.csv`: 上述广告指标加 `search_term,targeting,match_type`
- `placement.csv`: `date,campaign,placement,impression,click,spend,sales,order`
- `inventory.csv`: `sku,status,available,days_of_supply,units_shipped_t30,price,snapshot_date`

日期使用 `YYYY-MM-DD`。系统只使用 `today - attribution_lag_days`（默认 T-7）及更早的数据作决策，并以分子/分母汇总后计算 CTR、CVR、ACOS。

## 执行安全

- `DRY_RUN`：生成建议（默认）。
- `SHADOW`：生成可执行清单但不含任何 API 凭据/调用。
- `LIVE`：本实现故意拒绝执行，必须接入经审查的 `AmazonAdsExecutor` 后才可开启。

R06-R08（建组、拓词、捡漏）均标为 `PENDING_APPROVAL`；品牌词、新活动和超过预算护栏的操作也不会自动执行。

## 本机治理与 SSOT

项目通过 [AGENTS.md](AGENTS.md) 和 [governance/SSOT.md](governance/SSOT.md) 对齐本机 AI Agent Governance、AI Agent Manager 与 AI Sites 的 SSOT 规范。运行 `py -3.14 scripts/governance_check.py` 可验证项目桥接层；后续中央注册表变更仍需要人工审批，项目不会自动修改私有注册表。

项目现已作为 `ads-automation` 登记到私有 Governance 注册表，并采用 `project_root_execution` 范围；每次项目启动或上下文切换前仍须刷新 Governance startup context。

## 验证与交付

```powershell
# 项目桥接与版本文档约束
py -3.14 scripts/governance_check.py

# 规则引擎测试
./scripts/verify.ps1

# 虚拟 Operation Dashboard
./scripts/run_demo.ps1
```

真实广告接入前，必须完成 `CHECKLIST.md` 中的 API 执行器、人工审批和对账闭环项。
