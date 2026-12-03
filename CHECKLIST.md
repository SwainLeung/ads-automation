---
version: "1.1.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Project Checklist

## 每次项目启动 / 上下文切换

- [x] Local Agent Manager route preparation is required for non-trivial work.
- [x] SSOT bridge identifies canonical governance and project artifacts.
- [ ] Refresh the private Governance startup context before project commands.

## 每次变更交付

- [ ] Update `CHANGELOG.md` under `Unreleased` when behavior, data contract, safeguards or operator workflow changes.
- [ ] Update `README.md`, `WORKFLOW.md`, `AGENTS.md` or `VERSIONING.md` if their documented responsibility changes.
- [ ] Run `py -3.14 scripts/governance_check.py`.
- [ ] Run `./scripts/verify.ps1` for engine / exporter / dashboard changes.
- [ ] Run Agent Manager strict change-governance validation for scoped changed paths.

## 版本发布

- [ ] Choose the semantic version and move applicable `Unreleased` entries into a dated release section.
- [ ] Update the root documentation front matter to the release version.
- [ ] Update `STATUS.json` metrics and evidence references.
- [ ] Record validation evidence and outstanding human follow-ups.

## 运行安全

- [x] `DRY_RUN` is the only available operational mode without a reviewed executor.
- [x] Demo input is isolated from real input and marked fictional.
- [x] Register this project in the private AI Agent Governance registry with `project_root_execution` scope.
- [ ] Add a reviewed Amazon Ads API executor, external-write approval record and reconciliation workflow before enabling `LIVE`.
