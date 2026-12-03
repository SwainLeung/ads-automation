# 方法栈罗盘（SDD / DDD / BDD / TDD）

本文件定义 Ads automation 的变更方法栈、分级要求与当前成熟度。目标是让 AI coding **按同一套证据链强化项目**，而不是每次临时发挥。

## 1. 分层与产物

| 分级 | 适用 | 必需产物 |
|---|---|---|
| T0 | 纯文档/格式，≤2 文件 ≤30 行 | 变更说明；无需 spec 包 |
| T1 | 单一上下文行为变更 | `manifest` / `spec`（≥L2）/ `ddd` / `feature` / `tasks` / `trace` / `evidence/tdd.json` |
| T2 | 资金、权限、库存熔断、真值、迁移 | T1 全部 + `oracle/`（真值+哈希）/ `mutants.json` / `decisions/` |

目录约定：

```text
governance/changes/<CHANGE-ID>/
  manifest.json     范围、负责人、声明分级、文件清单
  spec.json         意图、验收、REQ（L2 起）
  ddd.json          限界上下文、统一语言、不变量
  features/*.feature  Gherkin，@req / @test 映射
  tasks.json        任务拆解
  trace.json        REQ → 任务 → 文件 → 测试
  evidence/tdd.json RED→GREEN 证据（测试哈希一致）
  oracle/           T2 真值
  mutants.json      T2 变异体
  decisions/        T2 签核
```

## 2. 四层怎么做

### SDD（规范驱动）

- L1：意图、范围、非目标；L2：可观察验收 + REQ；L3：边缘案例、NFR、错误语义。
- T1/T2 必须 L2 起；每个 REQ 至少一个验收句。
- 反例：只写“优化引擎”没有可验证验收 → 退回。

### DDD（领域驱动）

- 每个变更声明一个限界上下文（如 `ads.engine.validation`），列出统一语言与不变量。
- 不变量必须能在测试中找到对应断言；否则只是文档。
- 跨上下文变更拆包，不混在一个 manifest 里。

### BDD（场景驱动）

- 每个业务 REQ 至少一个 Gherkin 场景，`@test:` 指向真实测试名。
- 当前场景是“文档 + 映射”；下一步用 `steps.py` 或测试名绑定让场景可执行。
- 场景使用业务语言（“重复库存 SKU”），不写实现细节。

### TDD（测试驱动）

- 必须先 RED 再 GREEN；`evidence/tdd.json` 记录两阶段时间、退出码、测试文件哈希。
- 红绿测试哈希必须一致，且与当前测试文件一致；否则视为证据失效。
- 不允许为了过检补写“伪 RED”；无法补的历史用 decision 记录例外。

## 3. 机器检查

```powershell
python scripts/governance_selfcheck.py
```

检查项：

- STATUS 结构与新鲜度（过期只警告）；
- 每个变更包的 7 类必需产物；
- spec 级别与分级匹配；T2 必须有 oracle/mutants；
- feature 的 `@req`/`@test` 映射，测试名真实存在；
- TDD 红绿时间顺序、测试哈希一致；
- trace 覆盖 spec 的所有 REQ。

CI 已接入该脚本；失败即 PR 失败。

## 4. 当前成熟度

| 层 | 现状 | 缺口 | 下一步 |
|---|---|---|---|
| SDD | `.specify/` constitution + `specs/001` 的 spec/plan/tasks/checklist 齐全 | 仅有 1 个 feature；官方 CLI 未安装 | 新 feature 复制 `specs/001` 结构 |
| DDD | 1 个上下文、3 条不变量 | 未覆盖 R01–R12 全规则 | 按规则族补上下文 |
| BDD | 1 个场景，文档级 | 无 steps 执行 | 加 `steps.py` 绑定测试 |
| TDD | 1 条真实 RED→GREEN | 仅自检，非强制保护 | 已有 CI；建议开 Ruleset |
| 真值/变异 | T2 未涉及 | 无 oracle/mutants | 首个 T2 前补齐 |

## 5. 强化路线

1. **固化模板**：新变更从 `PILOT-ADS-001` 复制结构，先写 spec/DDD/场景再写代码。
2. **BDD 可执行**：为 `features/` 加 steps，把 `@test` 映射到 unittest 方法，场景失败即测试失败。
3. **T2 门禁**：资金/库存类变更强制 oracle 与 mutants；变异分数 <0.9 阻断。
4. **保护**：仓库转 public 或升级 Pro 后启用 Ruleset，让 CI 成为硬约束。

## 6. 判定标准

一个变更算“按罗盘执行”，必须同时满足：

- 有 L2 spec 且验收可观察；
- DDD 不变量有测试对应；
- feature 的 `@test` 真实存在；
- TDD 红绿哈希一致；
- trace 无孤儿 REQ；
- `governance_selfcheck.py` 通过。

缺一项即为“部分执行”，在 `governance/CHANGELOG.md` 记录缺口与补救计划。

## 7. SDD 部署（无 specify CLI）

本机未安装 `specify`，采用手工产物 + 机检：

- 宪法：`.specify/memory/constitution.md`
- Feature：`specs/001-duplicate-sku/{spec,plan,tasks}.md` + `checklists/requirements.md`
- 机检：`python scripts/sdd_check.py`（20 项）与 `python scripts/governance_selfcheck.py`（31 项）
- 说明：`docs/SDD-DEPLOYMENT.md`

这不是官方 Spec Kit 部署（没有 `/speckit.*` skills）；方法产物等价。安装 CLI 后可按文档迁移。
