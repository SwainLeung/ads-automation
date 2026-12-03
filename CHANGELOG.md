---
version: "1.1.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Changelog

所有值得用户或运营人员关注的变更记录在本文件中。格式遵循 Keep a Changelog 的 `Added / Changed / Fixed / Security` 分组；未发布变更先写入 `Unreleased`。

## [Unreleased]

### Planned

- Reviewed Amazon Ads API executor, approval ledger and reconciliation workflow before any `LIVE` capability.

## [1.1.0] - 2026-11-04

### Added

- Added the local governance and SSOT bridge to AI Agent Governance, AI Agent Manager and AI Sites conventions.
- Added an Operation Dashboard, fictional demo data and an auditable execution-order projection.
- Registered `ads-automation` in the private AI Agent Governance registry and completed its first startup-context preflight.
- Added a maintainable README / CHANGELOG / CHECKLIST / VERSIONING documentation system.

### Changed

- Retained rejected guardrail actions as audit-only records so the dashboard can show blocked work.
- Added machine-readable front matter to project and generated daily-report documentation.

### Security

- Kept live execution disabled; real input, output, traces, feedback and credentials remain isolated from source-controlled contracts.
