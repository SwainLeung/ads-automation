# SDD 部署说明（无 specify CLI）

## 评估

本机 **未安装** `specify`，但已安装 `uv`/`uvx`（0.11.32），Python 3.14 可用。

- **官方 Spec Kit 1.0 部署**：需要 `uv tool install specify-cli` 后执行 `specify init`，它会安装 `.specify/` 模板、agent skills（`/speckit.*`）、presets/extensions，并维护升级。没有 CLI 就**没有**这些命令与官方模板校验。
- **SDD 方法本身**：产物是 Markdown。可以手工完成 `constitution → specify → clarify → plan → checklist → tasks → analyze → implement → converge` 的等价流程，并用脚本机检一致性。

结论：**方法可以完整落地；官方工具部署不能宣称完成。** 本仓库采用“手工 SDD + 自检”的折中，后续安装 CLI 可迁移。

## 产物映射

| Spec Kit 阶段 | 命令 | 本仓库文件 | 状态 |
|---|---|---|---|
| Constitution | `/speckit.constitution` | `.specify/memory/constitution.md` | ✅ |
| Specify | `/speckit.specify` | `specs/001-duplicate-sku/spec.md` | ✅ |
| Clarify | `/speckit.clarify` | spec 无 `NEEDS CLARIFICATION` | ✅ |
| Plan | `/speckit.plan` | `specs/001-duplicate-sku/plan.md`（含 Constitution Check） | ✅ |
| Checklist | `/speckit.checklist` | `specs/001-duplicate-sku/checklists/requirements.md` | ✅ 全勾选 |
| Tasks | `/speckit.tasks` | `specs/001-duplicate-sku/tasks.md`（T001–T010） | ✅ |
| Analyze | `/speckit.analyze` | `scripts/sdd_check.py` + `governance_selfcheck.py` | ✅ 机检 |
| Implement | `/speckit.implement` | `evidence/tdd.json` 的真实 RED→GREEN | ✅ |
| Converge | `/speckit.converge` | `governance_selfcheck.py` 的 trace/TDD 检查 | ✅ |

## 机检

```powershell
python scripts/sdd_check.py
python scripts/governance_selfcheck.py
```

- `sdd_check.py`：constitution 版本、每个 feature 的 4 类产物、`NEEDS CLARIFICATION`、FR 编号、任务映射、checklist 勾选。
- `governance_selfcheck.py`：变更包产物、分级、BDD 映射、TDD 哈希、trace 覆盖。
- 两者都已接入 CI。

## 与官方 Spec Kit 的差距

| 能力 | 手工版 | 官方 CLI |
|---|---|---|
| `/speckit.*` 命令 | 无（手工写文件） | 有 |
| 官方模板/presets | 本项目裁剪模板 | 有，可升级 |
| extensions/workflows | 无 | 有 |
| 多 agent integration | 无 | 有 |
| 产物结构 | 对齐核心阶段 | 原生 |
| 机检 | 自写脚本 | `/speckit.analyze` |

## 后续安装（可选）

```powershell
uv tool install specify-cli
specify init . --integration copilot
```

注意：

1. 对已有项目执行 `specify init` 可能覆盖 `.specify/` 与 agent 指令文件，先备份并审查 diff。
2. 安装后可用 `/speckit.analyze` 替代部分自检，但**不要删除** `governance_selfcheck.py`（它绑定本项目的变更包与 TDD 证据）。
3. 若只想要命令而暂不迁移，可在独立目录 `specify init` 后对比模板，再手工合并。

## 判定

一个 feature 算“SDD 完成”，需同时满足：

- constitution 存在且版本化；
- spec 无待澄清项、验收可测；
- plan 有 Constitution Check；
- tasks 覆盖 FR 且全部勾选；
- `sdd_check.py` 与 `governance_selfcheck.py` 通过。

当前 `001-duplicate-sku` 满足以上条件（11 项测试）。
