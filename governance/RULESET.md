# main 分支保护（Ruleset）

- Ruleset：`main-protection`（id `28733621`）
- 目标：默认分支 `main`
- 规则：必须 PR、必需检查 `test` 通过、禁删除、禁强推
- 绕过角色：无

变更流程：分支 → PR → CI（`test`）通过 → squash 合并。直推 `main` 会被 GitHub 拒绝。
