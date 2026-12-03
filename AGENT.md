---
version: "1.0.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# AGENT.md
# 亚马逊 SP 广告自动化投放 Agent —— 规范与实施手册

> 版本：v1.0
> 适用范围：Amazon Sponsored Products（美国站，USD）
> 输入来源：`标准.xls`（投放 SOP 10 条）、`标准1006.xls`（近 30 天基准案例）、`advertising_dashboard_demo.html`（数据模型与看板契约）
> 输出：可执行的投放决策（否定、调价、调预算、拓词、建组、暂停）及审计日志

---

## 0. 文档定位

本文件把"人工 SOP 纸条"升级为"可被 Agent 按日执行的规则引擎"。三层结构：

| 层 | 来源 | 本文件对应章节 |
|---|---|---|
| **数据层**（看什么） | 仪表盘 demo 的报表模型 | 第 2、3 章 |
| **目标层**（打多少） | `标准1006.xls` 的目标反推法 | 第 4 章 |
| **决策层**（怎么打） | `标准.xls` 的 10 条 + 增强规则 | 第 5、6 章 |
| **执行层**（何时打、打完记什么） | 本文补全 | 第 7、8、9 章 |

**Agent 边界**：
- ✅ 允许：读取报表 → 计算 → 生成操作建议 → 经护栏校验 → 调 API 执行 → 记录
- ❌ 不允许：修改 Listing 文案/主图、修改价格、清库存、新建广告账户结构以外的操作
- ⚠️ 需人工审批：单日预算变动 > 20%、新建广告活动、否定"品牌词"

---

## 1. 源材料解读

### 1.1 `标准.xls` —— 原始 SOP 的 10 条

| # | 原文 | 本质 | 可自动化程度 |
|---|---|---|---|
| 1 | 曝光量参考对标竞品，结合实际定目标 | 目标规划 | 半自动（竞品数据需外部） |
| 2 | 点击率"千分之5%" | 目标设定 | 全自动（需消歧，见 1.5） |
| 3 | 转化率设最低阈值，新品先跑再优化 | 止损 | 全自动 |
| 4 | 目标单量反推前面数据 | 目标规划 | 全自动 |
| 5 | 某词点击 >10 无转化 → 暂停 | 否定词 | 全自动 |
| 6 | 转化率好 → 预算 +10% | 加预算 | 全自动（需补阈值） |
| 7 | 自动广告出单词 → 单独建组精准投放 | 收割 | 半自动（建组需审批） |
| 8 | 已出单词 → 词组匹配拓词 | 拓词 | 全自动 |
| 9 | 已出单词 → $0.1 跑精准/广泛/词组捡漏 | 捡漏 | 全自动（需隔离） |
| 10 | 投放美国时间 9:00–18:00 | 分时 | 半自动（API 限制，见 R09） |

### 1.2 `标准1006.xls` —— 基准案例（本文所有算例的基础）

```
近 30 天实际：曝光 41,830 · 点击 643 · 订单 60
目标推导链：
  目标单量 78
  ÷ 目标 CVR 10%  → 目标点击 780
  ÷ 目标 CTR 1.5% → 目标曝光 52,000
规则阈值补充：CVR > 15% 且 订单 > 2 → 预算 +10%
```

**这是一份"自洽"的目标**（52,000 × 1.5% = 780；780 × 10% = 78），但它**没有 Spend / Sales / CPC**，因此无法计算 ACOS —— 这是源材料最大的缺口（见 1.5）。

### 1.3 `advertising_dashboard_demo.html` —— 数据与看板契约

该文件虽为演示，但**其数据模型可直接作为 Agent 的输入 Schema**：

- **三张核心报表**：Advertised Product（SKU 维度）、Search Term（搜索词 × 匹配方式）、Placement（广告位维度）
- **三张辅助表**：Inventory（FBA 库存健康）、Asin Info（主图/品牌）、Parent Asin（父子关系）
- **粒度**：日 / 周 / 月，支持筛选级联（Portfolio → Parent ASIN → ASIN → Campaign）
- **内置派生指标**：CTR / CPC / CVR / ACOS 均为**加权汇总**（先加分子分母再相除，不是比率的平均）
- **归因口径**：Sales、Order 为 7 天归因
- **库存模型**：`可售天数 = available ÷ (units-shipped-t30 ÷ 30)`

> ⚠️ 看板注释中的日期（Search Term "2025-05-21 起"、Placement "2025-05-19 起"）与 demo 数据的 `d0=2026-01-01` 不一致，真实接入时必须先做**日期对齐校验**。

### 1.4 三者关系

```
标准1006.xls  ──提供──▶  目标值（订单 78 / 点击 780 / 曝光 52,000）
       ▲                          │
       │                          ▼
标准.xls  ──提供──▶  10 条决策规则  ──▶  Agent 规则引擎
                                        ▲
advertising_dashboard_demo.html ──提供──┘  数据 Schema + 指标口径 + 库存联动
```

### 1.5 原文中的歧义与缺口（**必须在实现前解决**）

| 编号 | 问题 | 风险 | 本文处理 |
|---|---|---|---|
| G1 | "点击率，千分之5%" | "千分之5"=0.5%，与"5%"矛盾；案例目标为 1.5%，实际 1.537% | **解析为 1.5%**，并做成配置项 `TARGET_CTR`，优先取案例值 |
| G2 | 无 Spend / Sales / CPC / 毛利率 | **无法算 ACOS、无法定出价** | 新增 `TARGET_ACOS`、`GROSS_MARGIN`、`BREAKEVEN_ACOS` 三个必填配置 |
| G3 | "点击 >10 无转化"未定义归因窗口 | 7 天归因下，近 7 天数据不完整，会误杀 | 只使用 **T−7 及更早** 的数据做否定决策 |
| G4 | "转化率好"在 `标准.xls` 无阈值 | 无法执行 | 采用 `标准1006.xls` 的 CVR>15% 且 订单>2 |
| G5 | "美国时间 9:00–18:00" 未指明时区 | ET/PT 差 3 小时，偏差巨大 | 默认 **America/New_York**，配置项 `AD_SCHEDULE_TZ` |
| G6 | 规则 9 的 $0.1 出价 | 可能低于类目最低竞价导致零曝光 | 执行前查 `suggestedBid` 下限；连续 3 天零曝光则提至下限 ×1.05 |
| G7 | 规则 7/8/9 用"同一批词" | 会自我竞争、重复扣费 | 明确三组必须**分广告活动隔离**，且主组优先拿量（见 R06-R08） |
| G8 | 完全没有库存联动 | 断货仍投广告 = 纯烧钱 + 伤自然排名 | 新增 **R10 库存熔断**（P0 优先级） |
| G9 | 没有出价调整规则 | 调预算 ≠ 调效率 | 新增 **R11 出价规则** |

---

## 2. 数据模型（输入契约）

### 2.1 报表清单

| 报表 | 主键 | 用途 | 必需字段 |
|---|---|---|---|
| **Advertised Product** | (日期, 广告活动, SKU) | SKU 维度效果 | impression, click, spend, sales, order, portfolio, campaign, sku, date |
| **Search Term** | (日期, 广告活动, 搜索词, 匹配方式) | 词级决策 | + targeting, match_type, search_term |
| **Placement** | (日期, 广告活动, 广告位) | 广告位调价 | + placement, bidding_strategy |
| **Inventory** | SKU（快照） | 熔断 | fba_inventory_level_health_status, available, inbound, days_of_supply, units_shipped_t30, age_180_plus, recommended_ship_in_qty, ship_date, price |
| **Asin Info** | ASIN | 主图/品牌 | image_url, brand |
| **Parent Asin** | SKU → ASIN → Parent | 层级聚合 | sku, asin, parent_asin |

### 2.2 量纲与编码（**沿用 demo 以降低迁移成本**）

```
spend / sales : 整数，单位 = 美分（展示时 ×0.01）
impression / click / order : 整数
date : uint16，相对 D0 的天数偏移（D0 由数据源定义，需每日校验）
```

**枚举**：

| 字段 | 取值 |
|---|---|
| `match_type` | EXACT(0) / PHRASE(1) / BROAD(2) / AUTO(3) / ASIN定向(4) / 类目定向(5) / 主题定向(6) / OTHER(7) |
| `placement` | Top of Search / Rest of search / Product pages / Off Amazon |
| `inv_status` | 0 断货 / 1 低库存 / 2 健康 / 3 冗余 / 9 未评级 / 10 无数据 |
| `bidding_strategy` | Dynamic bids - down only / up and down / Fixed bids / ruleBased |

**Search Term 的匹配方式归类**（demo 已有逻辑，必须继承）：
```
close-match / loose-match / substitutes / complements  → AUTO
category=      → 类目定向
asin= / asin-expanded= → ASIN 定向
keyword-group= → 主题定向
"-"            → 按投放内容归类
```

**ASIN 类搜索词**：`^B0[A-Z0-9]{8}$` 开头的 10 位编码，需单独进入"商品投放"分析分支，不参与关键词否定。

### 2.3 层级

```
Portfolio → Parent ASIN → ASIN → SKU → (Campaign, Ad Group)
```
聚合时**必须**先合并分子分母再算比率；父体/子体行的库存状态显示为"各状态 SKU 数量集合"。

---

## 3. 指标定义（**唯一口径，禁止各模块自行计算**）

```python
CTR  = click / impression
CPC  = spend / click
CVR  = order / click
ACOS = spend / sales
ROAS = sales / spend
CTR  = click / impression
CVR  = order / click
```

**汇总规则**：任何层级（SKU / ASIN / 父体 / 广告活动 / 广告位 / 搜索词）的比率指标一律
`sum(分子) / sum(分母)`，**不得对比率求算术平均**。

**归因**：Sales / Order 为 7 天归因。`as_of_date = today − 7`，所有决策只使用 `as_of_date` 及更早的数据。

**派生决策指标**：

```python
# 目标 CPC（由目标 ACOS 反推，这是出价的核心公式）
target_cpc = target_acos * price * cvr

# 单次点击可承受成本上限
max_cpc = breakeven_acos * price * cvr     # breakeven_acos = 毛利率

# 库存可售天数
dos = available / (units_shipped_t30 / 30)

# 词的浪费金额（用于否定决策）
waste = spend - order * target_cpc
```

---

## 4. 目标规划引擎

### 4.1 反推公式链

```python
target_order    = 目标单量
target_click    = target_order / target_cvr
target_impress  = target_click / target_ctr
# 反向校验
assert abs(target_impress * target_ctr - target_click) < 1
assert abs(target_click * target_cvr - target_order) < 1
```

### 4.2 案例精算（`标准1006.xls`）

| 指标 | 实际（近 30 天） | 目标 | 变化 |
|---|---|---|---|
| 曝光 | 41,830 | 52,000 | **+24.31%** |
| 点击 | 643 | 780 | **+21.31%** |
| CTR | **1.5372%** | 1.5% | −2.42% |
| CVR | **9.3313%** | 10% | **+7.17%** |
| 订单 | 60 | 78 | **+30.00%** |

**关键洞察（增强分析）**：

1. **目标 CTR（1.5%）实际低于当前 CTR（1.537%）** → 说明规划时对 CTR 做了保守处理。**CTR 不是瓶颈，不需要为 CTR 单独加预算**。
2. **真正的瓶颈是 CVR**：9.33% → 10%，需 +7.17%。这正好对应 R03（CVR 止损）与 R04（否定低效词）。
3. **缺口敏感性**：
   - 若 CVR **不提**（维持 9.33%），要出 78 单需 `78/0.093313 = 836` 点击 → 需曝光 `836/0.015372 = 54,385`（比计划多 **2,385 曝光**，且点击要多 **56 次**）
   - 若点击 **不涨**（维持 643），要出 78 单需 CVR = `78/643 = 12.13%`（+30%，不现实）
   - ⇒ **必须走"CVR 微升 + 曝光放量"的组合路径**，单一杠杆都无法达成。
4. **订单增长的乘法分解**：`1.30 = 1.0717 (CVR) × 1.2131 (点击)`，两者缺一不可。

### 4.3 目标刷新节奏

| 周期 | 动作 |
|---|---|
| 每日 | 只做**执行层**决策（否定/调价/预算），不改目标 |
| 每周一 | 用滚动 30 天重算实际 CTR/CVR，若偏差 > 20%，触发目标重校准 |
| 每月 1 日 | 重跑完整反推链，需人工确认 |

**新品保护期**：上线 14 天内不做目标考核、不做 R03 暂停，只做 R04 否定 + R10 库存。

---

## 5. 决策规则集

### 规则总表

| ID | 名称 | 优先级 | 频率 | 作用对象 | 来源 |
|---|---|---|---|---|---|
| R01 | 目标校准 | P3 | 周/月 | Campaign | 标准#1/#4 |
| R02 | 曝光/CTR 健康检查 | P2 | 日 | Campaign / Targeting | 标准#2 |
| R03 | CVR 下限止损 | P1 | 日 | Campaign / Targeting | 标准#3 |
| R04 | 否定关键词 | P1 | 日 | Search Term | 标准#5 |
| R05 | 预算提升 | P2 | 日 | Campaign | 标准#6 |
| R06 | 出单词收割（精准） | P3 | 周 | 新建 Ad Group | 标准#7 |
| R07 | 拓词（词组） | P3 | 周 | 新建 Ad Group | 标准#8 |
| R08 | 捡漏（$0.1 三匹配） | P3 | 周 | 新建 Campaign | 标准#9 |
| R09 | 分时投放 | P2 | 日×2 | Campaign | 标准#10 |
| R10 | **库存熔断** | **P0** | 日 | SKU → Ad Group | **增强** |
| R11 | **出价调整** | P1/P2 | 日 | Targeting | **增强** |
| R12 | **广告位调价** | P2 | 周 | Campaign Placement | **增强（Placement 报表）** |

**冲突消解**：`P0 > P1 > P2 > P3`；同优先级按"预估节省金额 / 预估增量利润"降序；同一实体同一日最多执行 1 条规则。

---

### R01 目标校准（P3，周/月）

**输入**：滚动 30 天 `impression / click / order`，配置 `TARGET_ORDER`、`TARGET_CVR`、`TARGET_CTR`

**逻辑**：
```python
actual_ctr = click / impression
actual_cvr = order / click
if abs(actual_ctr - target_ctr) / target_ctr > 0.20:  alert("CTR 目标失准")
if abs(actual_cvr - target_cvr) / target_cvr > 0.20:  alert("CVR 目标失准")

# 自适应兜底：目标 CTR 不得低于实际值的 95%（避免像案例中目标低于实际）
target_ctr = max(target_ctr, actual_ctr * 0.95)
```

**动作**：只输出建议，不自动改目标；写入 `plan_log`。

---

### R02 曝光/CTR 健康检查（P2，日）

```python
if impression < target_impress * 0.80:
    → 诊断：预算耗尽？出价过低？匹配过窄？
      if budget_utilization > 0.95: 触发 R05 反向（检查是否需加预算）
      elif 曝光份额 < 0.3:        建议提价 10%（走 R11）
      else:                        建议拓词（走 R07）/ 放宽匹配

if ctr < target_ctr * 0.70:
    → 不自动改 Listing；输出告警 + 建议（主图/标题/价格）
    → 收紧匹配类型：BROAD → PHRASE（需审批）
```

**注意**：CTR 主要受 Listing 质量影响，Agent **只告警不自动处理**。

---

### R03 CVR 下限止损（P1，日）

```python
CVR_FLOOR = 0.08          # 默认 8%，新品 14 天保护期内跳过
MIN_CLICKS = 20           # 样本量门槛，避免小样本误判

if click >= MIN_CLICKS and cvr < CVR_FLOOR:
    if cvr < CVR_FLOOR * 0.6:   action = "PAUSE targeting"
    else:                       action = "BID −20%"
```

**冷却**：同一 target 7 天内不重复降价。

---

### R04 否定关键词（P1，日）—— 标准#5 的工程化

**原文**："设定投放某一个单词，点击超过 10 次没有转化，暂停投放"

**增强后的判定**（解决 G3：归因窗口 + 花费门槛）：

```python
AS_OF = today − 7                     # 7 天归因，留出归因滞后
WINDOW = AS_OF − 30 天 ~ AS_OF
CLICK_THRESHOLD = 10
SPEND_THRESHOLD = 10 * target_cpc     # 增强：花费也要够大才值得否定

for term in search_terms_in_window:
    if term.is_asin_format: continue              # B0xxxxxxxx 走商品投放分支
    if term.click > CLICK_THRESHOLD and term.order == 0 and term.spend >= SPEND_THRESHOLD:
        neg_type = "NEGATIVE_EXACT"                # 默认精确否定
        if term.is_single_word or term.order == 0 in 词组匹配下: 
            neg_type = "NEGATIVE_PHRASE"           # 单词/词组层面无转化 → 词组否定
        emit(action=neg_type, term=term.text, reason=...)
```

**否定类型决策表**：

| 情形 | 否定类型 | 理由 |
|---|---|---|
| 长尾词，仅该完整词无转化 | **精确否定** | 保留其变体 |
| 单词级根因（如 "cheap"） | **词组否定** | 阻断所有含该词的长尾 |
| 品牌词无转化 | **禁止自动否定** | 转人工（可能是竞品拦截策略） |
| ASIN 类搜索词 | **不否定，转商品投放排除** | 走 `asin` 排除逻辑 |

**保护名单**：`BRAND_TERMS`（自身品牌词）、`PROTECTED_TERMS`（人工白名单）。

---

### R05 预算提升（P2，日）—— 标准#6 的工程化

**原文（含 1006 补充）**：`CVR > 15% 且 订单 > 2 → 预算 +10%`

**增强护栏**（防止无限膨胀）：

```python
if cvr > 0.15 and order > 2 and budget_utilization > 0.80:   # 增强：预算真的跑满了才加
    new_budget = min(
        budget * 1.10,
        budget * (1 + 0.20 * days_since_last_raise),          # 周涨幅上限 20%
        budget_cap                                            # 硬顶
    )
    if days_since_last_raise < 7: skip("冷却期未到")
    emit(action="BUDGET_SET", value=new_budget)
```

**回滚条件**（增强）：
```python
if 加预算后 7 天内 cvr < 0.15 or acos > target_acos * 1.3:
    → 预算回滚至加预算前
```

---

### R06 出单词收割（P3，周）—— 标准#7

```python
# 从 AUTO 广告活动中找出订单词
candidates = [t for t in auto_terms if t.order >= 1 and t.cvr >= target_cvr]

# 去重：已在手动精准组中的跳过
candidates = [t for t in candidates if t.text not in existing_exact_targets]

for t in candidates[:MAX_NEW_PER_WEEK]:      # 限流，默认 10 个/周
    emit(action="CREATE_EXACT_ADGROUP",
         campaign="[收割]" + t.source_campaign,
         keyword=t.text, match="EXACT",
         bid = min(t.actual_cpc * 1.15, max_cpc))   # 用实际 CPC × 1.15 抢量，但不超承受上限
```

**护栏**：
- 新建广告组需**人工审批**（P3）
- 收割后原 AUTO 组**不暂停**该词（保留自然发现能力）
- 单广告组关键词数 ≤ 5，避免预算稀释

---

### R07 拓词（P3，周）—— 标准#8

对 **R06 已收割的词**（注意：不是任意出单词，避免与主组冲突）：

```python
for kw in harvested_keywords:
    emit(action="CREATE_PHRASE_ADGROUP",
         keyword=kw.text, match="PHRASE",
         bid = kw.exact_bid * 0.85)          # 词组匹配出价略低于精准
```

**隔离要求**：短语组与精准组必须**分属不同 Campaign**，否则精准组会抢走短语组流量，导致归因混乱。

---

### R08 捡漏（P3，周）—— 标准#9

```python
for kw in harvested_keywords:
    for mt in ["EXACT", "BROAD", "PHRASE"]:
        bid = max(0.10, category_min_bid)        # 解决 G6：不低于类目底价
        emit(action="CREATE_LEAKAGE_ADGROUP",
             campaign="[捡漏]" + kw.text,
             keyword=kw.text, match=mt, bid=bid)
```

**强化规则**：
- 捡漏 Campaign **日预算极低**（默认 $5），避免预算失控
- 捡漏组**不参与** R05 预算提升
- 连续 3 天曝光 = 0 → 提价至 `min_bid * 1.05`，仍为 0 → 关停该词（G6 处理）
- 连续 14 天 ACOS > `target_acos × 2` → 关停

---

### R09 分时投放（P2，日×2）—— 标准#10

**原文**：投放美国时间 9:00–18:00

**技术现实**：Amazon Ads API **不支持**广告活动级时段设置。可行方案：

| 方案 | 实现 | 推荐度 |
|---|---|---|
| A. 出价切换（推荐） | 9:00 恢复基准出价；18:00 降至基准 30% | ⭐⭐⭐⭐ |
| B. 预算规则 | 时段外压低日预算 | ⭐⭐⭐ |
| C. 第三方分时工具 | 外部 ERP 调价 | ⭐⭐（依赖供应商） |

**默认采用方案 A**：
```python
TZ = "America/New_York"
on_hours  = 09:00 – 18:00
# 每日 08:55 ET
emit(action="RESTORE_BIDS", campaign=..., ratio=1.0)
# 每日 18:05 ET
emit(action="SCALE_BIDS", campaign=..., ratio=0.30)
```

**注意**：分时是**放大器**，不能替代出价/否定。若某词 24h 数据都差，分时救不了它。

---

### R10 库存熔断（P0，日）—— **增强，源材料完全缺失**

**为什么必须加**：断货时继续投广告 = 100% 无效花费，且会损害自然排名（点击后无转化）。`advertising_dashboard_demo.html` 已内置库存健康表，说明这是设计者认可的数据源。

```python
for sku in active_skus:
    inv = inventory_snapshot(sku)              # 快照日期 ≠ 数据日期，需标注
    if inv is None: 
        alert("无库存数据，保持现状"); continue
    
    if inv.status == 0:                        # 断货
        emit(action="PAUSE_ADGROUP", sku=sku, reason="OUT_OF_STOCK")
    
    elif inv.status == 1:                      # 低库存
        if inv.dos < 14:  emit("PAUSE",  sku)
        elif inv.dos < 21: emit("BID −30%", sku)
    
    elif inv.status == 3:                      # 冗余
        # 允许放量，但需人工确认清货策略
        alert("冗余库存，可考虑提价放量")
```

**库存数据时效**：快照日期 `invDate` 与广告数据日期**不同步**（demo 中 `invDate=2026-04-30`）。若快照超过 **3 天**未更新 → 降级为告警，不执行暂停（防止因数据陈旧误杀）。

---

### R11 出价调整（P1/P2，日）—— **增强，源材料完全缺失**

**核心公式**（结合第 3 章）：
```python
target_cpc = target_acos * price * cvr
max_cpc    = breakeven_acos * price * cvr
```

**决策矩阵**：

| 条件（滚动 14 天，样本 click ≥ 15） | 动作 |
|---|---|
| ACOS > target_acos × 1.3 且 CVR < target_cvr | **出价 −15%** |
| ACOS > target_acos × 1.3 且 CVR ≥ target_cvr | **出价 −5%**（转化好但太贵，小幅压） |
| ACOS < target_acos × 0.8 且 曝光份额 < 0.5 | **出价 +10%**（便宜且吃不饱，抢量） |
| ACOS < target_acos × 0.8 且 曝光份额 > 0.8 | 保持（已吃满） |
| ACOS 在 [0.8, 1.3] × target | 保持 |

**护栏**：
- 单次调整幅度 ≤ 15%
- 单个 target 单日 ≤ 1 次调整
- 出价下限 = `category_min_bid`，上限 = `max_cpc`
- 调价后 7 天内不重复调整（除非触发 P0）

---

### R12 广告位调价（P2，周）—— **增强，来自 Placement 报表**

```python
for campaign, placement in placement_report:
    acos_p = placement.acos
    if acos_p > target_acos * 1.4 and placement.click > 30:
        emit("PLACEMENT_BID_ADJ", delta = −20%)
    elif acos_p < target_acos * 0.7 and placement.click > 30:
        emit("PLACEMENT_BID_ADJ", delta = +15%)
```

**Top of Search 特殊处理**：TOS 通常 CTR 高、CVR 高、ACOS 也高。若 TOS 的 **CVR > 1.5 × 其他广告位**，即使 ACOS 超标也**只降 5%**（保护高价值位）。

**Placement 数据断档告警**：demo 注释提到"缺 2025-09-04 和 2025-12-05 至 12-29 共 26 天"。Agent 必须做**断档检测**：若窗口内缺失 > 10% 天数 → 该周不做 R12。

---

## 6. 护栏与风控（**任何规则输出都必须过这一层**）

| 编号 | 护栏 | 阈值 | 违反时 |
|---|---|---|---|
| GD-1 | 单次出价变动 | ≤ 15% | 截断至 15% |
| GD-2 | 单次预算变动 | ≤ 20% | 截断或转人工 |
| GD-3 | 单活动单日操作次数 | ≤ 2 | 丢弃多余 |
| GD-4 | 单账户单日操作总数 | ≤ 500 | 丢弃并告警 |
| GD-5 | 单日总预算变动 | ≤ 账户日预算 × 30% | 截断 |
| GD-6 | 新品保护期 | 14 天 | 跳过 R03/R11 |
| GD-7 | 归因滞后 | 只用 T−7 前数据 | 窗口自动前移 |
| GD-8 | 库存快照时效 | ≤ 3 天 | 降级为告警 |
| GD-9 | 断档检测 | 缺失 > 10% | 跳过该周期规则 |
| GD-10 | 品牌词保护 | 白名单 | 不自动否定 |
| GD-11 | 样本量 | click ≥ 15（出价）/ ≥ 10（否定） | 跳过 |
| GD-12 | 回滚触发 | 调整后 7 天指标恶化 > 30% | 自动回滚 |

**执行模式**：
- `DRY_RUN`（默认）：只输出建议，不调 API
- `SHADOW`：调 API 但立即撤销（验证权限与幂等）
- `LIVE`：真实执行，**需人工开启 + 每日额度确认**

---

## 7. 每日运行循环（Pipeline）

```
┌─ 00:30 ET ────────────────────────────────────────────┐
│ 1. INGEST   拉取 T−7 及更早的 4 张报表 + 库存快照        │
│ 2. VALIDATE 日期对齐 / 断档检测 / 量纲校验 / 主键去重     │
│ 3. COMPUTE  加权聚合 → 派生指标 → 库存 DOS              │
│ 4. PLAN     顺序执行规则：                              │
│             P0: R10 库存熔断                            │
│             P1: R04 否定 → R03 CVR止损 → R11 出价       │
│             P2: R05 预算 → R02 健康检查 → R12 广告位    │
│             P3: R06/R07/R08（仅周一）→ R01（仅周一）     │
│ 5. GUARD    逐条过第 6 章护栏，标记 PASS/TRUNCATE/REJECT │
│ 6. EXECUTE  按模式执行（DRY_RUN/SHADOW/LIVE）           │
│ 7. LOG      写审计日志 + 生成日报                        │
└───────────────────────────────────────────────────────┘
┌─ 08:55 ET ─┐ RESTORE_BIDS（R09）
┌─ 18:05 ET ─┐ SCALE_BIDS  （R09）
```

**幂等性要求**：每条 action 带 `idempotency_key = hash(rule_id + entity_id + action + date)`，重复执行直接跳过。

---

## 8. 输出契约

### 8.1 Action Schema

```json
{
  "action_id": "uuid",
  "idempotency_key": "sha256:...",
  "rule_id": "R04",
  "priority": "P1",
  "entity": {
    "level": "search_term",
    "campaign_id": "...",
    "ad_group_id": "...",
    "term": "cheap roller skate",
    "match_type": "BROAD",
    "sku": "..."
  },
  "action": "NEGATIVE_PHRASE",
  "before": null,
  "after": { "negative_keyword": "cheap roller skate", "match": "PHRASE" },
  "evidence": {
    "window": "2026-03-01..2026-04-23",
    "impression": 1200, "click": 18, "order": 0,
    "spend": 12.60, "target_cpc": 0.70
  },
  "rationale": "点击 18 > 10，订单 0，花费 $12.60 > 10×target_cpc $7.00",
  "guardrails": { "GD-11": "PASS (click 18 ≥ 10)", "GD-10": "PASS (非品牌词)" },
  "expected_impact": { "monthly_saving_usd": 12.6 },
  "mode": "DRY_RUN",
  "status": "PENDING_REVIEW"
}
```

### 8.2 日报字段

```
日期 / 数据窗口 / 目标达成率（曝光·点击·CTR·CVR·订单）
各规则触发数 / 执行数 / 被护栏拦截数
预估节省金额 / 预估增量订单
Top10 操作明细
异常告警（数据断档 / 库存无数据 / 目标失准 > 20%）
```

### 8.3 看板联动

Agent 的每条建议应可通过 `action_id` 回链到 `advertising_dashboard_demo.html` 的对应行（SKU / 搜索词 / 广告活动），用于人工复核。

---

## 9. 配置参数表

```yaml
# ===== 目标层 =====
target_order: 78                    # 来自 标准1006
target_cvr: 0.10
target_ctr: 0.015                   # G1 消歧结果
target_acos: 0.25                   # G2 必填，需业务确认
gross_margin: 0.35                  # G2 必填 → breakeven_acos
breakeven_acos: 0.35

# ===== 规则阈值 =====
cvr_floor: 0.08                     # R03
cvr_boost_threshold: 0.15           # R05
order_boost_threshold: 2            # R05
budget_boost_ratio: 1.10            # R05
budget_boost_cooldown_days: 7       # R05 增强
click_neg_threshold: 10             # R04
spend_neg_multiplier: 10            # R04 增强
new_product_grace_days: 14          # 新品保护

# ===== 出价 =====
bid_step_max: 0.15                  # R11 / GD-1
bid_cooldown_days: 7
leakage_bid: 0.10                   # R08
leakage_daily_budget: 5             # R08

# ===== 库存 =====
inv_dos_pause: 14                   # R10
inv_dos_reduce: 21
inv_snapshot_max_age_days: 3

# ===== 分时 =====
ad_schedule_tz: "America/New_York"  # G5
ad_hours_start: "09:00"
ad_hours_end: "18:00"
off_hour_bid_ratio: 0.30

# ===== 执行 =====
mode: "DRY_RUN"                     # DRY_RUN / SHADOW / LIVE
attribution_lag_days: 7
max_daily_actions: 500
```

---

## 10. 验收测试

| # | 测试 | 期望 |
|---|---|---|
| T1 | 输入 `标准1006` 的 41,830/643/60 | 反推出 52,000 / 780 / 78，误差 0 |
| T2 | 某词 9 次点击 0 单 | R04 **不**触发（样本不足） |
| T3 | 某词 11 次点击 0 单，花费 $3 | R04 **不**触发（花费 < 10×target_cpc） |
| T4 | 某词 15 次点击 0 单，花费 $12 | R04 触发，生成 PHRASE 否定 |
| T5 | 某词 30 次点击 0 单，且词为品牌词 | GD-10 拦截，转人工 |
| T6 | SKU 断货 | R10 立即 PAUSE，且优先级高于 R04 |
| T7 | 数据窗口含 15 天断档 | R12 跳过该周 |
| T8 | 调价 +20% | GD-1 截断至 +15% |
| T9 | 同一 action 执行两次 | 幂等键命中，第二次跳过 |
| T10 | 加预算后 7 天 ACOS 恶化 35% | 自动回滚 |
| T11 | 目标 CTR 1.5%，实际 1.537% | R01 不告警（偏差 < 20%） |
| T12 | CVR 9.33% → 目标 10% 的可达性 | 输出"需 +7.17% CVR 或 +21.3% 点击"的双路径提示 |

---

## 11. 已知缺口与待确认（**上线前必须闭环**）

| # | 缺口 | 影响 | 建议 |
|---|---|---|---|
| O1 | 无 Spend / Sales 数据 | 无法算 ACOS，R11 出价规则无法执行 | 在 Advertised Product 报表中补 `spend` / `sales` |
| O2 | 无毛利率 | 无法算 `breakeven_acos`，出价上限失真 | 业务方提供，或按品类默认 35% |
| O3 | 无竞品曝光基准 | R01 的"对标竞品"无法落地 | 接入第三方（Helium10 / 卖家精灵）或降级为历史同比 |
| O4 | 目标 CTR 原文歧义 | 可能导致目标偏低 | 已解析为 1.5%，需业务确认 |
| O5 | 库存快照与广告数据日期不同步 | R10 可能基于陈旧数据 | 要求库存快照每日更新，或加 3 天时效护栏 |
| O6 | Placement 数据断档 | R12 周期性失效 | 数据源修复；Agent 侧已加断档检测 |
| O7 | 规则 7/8/9 的广告组命名与隔离规范 | 可能导致自我竞争 | 见 R06–R08 的 Campaign 命名约定 `[收割]/[拓词]/[捡漏]` |
| O8 | 7 天归因导致近 7 天数据不完整 | 误杀风险 | 已在 R04/R05 中用 `T−7` 窗口 |

---

## 附录 A：案例精算全表

```
输入（近 30 天）
  impression = 41,830
  click      = 643
  order      = 60

实际派生
  CTR = 643 / 41,830   = 1.5372%
  CVR = 60  / 643      = 9.3313%

目标反推
  target_order   = 78
  target_click   = 78 / 0.10 = 780
  target_impress = 780 / 0.015 = 52,000
  ✓ 52,000 × 1.5% = 780
  ✓ 780 × 10%     = 78

增长率
  曝光: 52,000 / 41,830 = 1.2431  (+24.31%)
  点击: 780 / 643       = 1.2131  (+21.31%)
  订单: 78 / 60         = 1.3000  (+30.00%)
  CTR : 1.5% / 1.5372%  = 0.9758  (−2.42%)  ← 目标低于实际
  CVR : 10% / 9.3313%   = 1.0717  (+7.17%)

交叉校验
  1.2431 × 0.9758 = 1.2131  ✓（曝光×CTR=点击）
  1.2131 × 1.0717 = 1.3000  ✓（点击×CVR=订单）

敏感性（单杠杆失效时）
  若 CVR 维持 9.3313%：需点击 78/0.093313 = 836  (+30.0%)
                       需曝光 836/0.015372 = 54,385 (+30.0%)
  若点击维持 643     ：需 CVR 78/643 = 12.13%   (+30.0%)

结论
  CVR 是瓶颈（需 +7.17%），点击是必要支撑（需 +21.31%）。
  优先执行 R04（否定低效词，直接提 CVR）+ R05/R11（放量提点击）。
```

## 附录 B：术语表

| 术语 | 含义 |
|---|---|
| 曝光份额 | Impression Share，实际曝光 / 可获得曝光 |
| DOS | Days of Supply，可售天数 |
| 收割 | 把自动广告出单词搬到手动精准组 |
| 拓词 | 把已出单词用词组匹配扩展流量 |
| 捡漏 | 用极低出价（$0.1）在已出单词上捡剩余流量 |
| 归因窗口 | 点击后计入转化的天数，SP 默认 7 天 |
| 熔断 | 触发硬条件时立即执行、不可被低优先级规则覆盖的动作 |

---

**文档结束。**
