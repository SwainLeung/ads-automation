---
version: "1.0.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Governance Bridge Changelog

## 2026-12-03

- Added `.specify/memory/constitution.md` (v1.0.0) and `specs/001-duplicate-sku/` (spec, plan, tasks, requirements checklist) as the CLI-free SDD baseline.
- Added `scripts/sdd_check.py` (20 checks) and wired it into CI alongside `governance_selfcheck.py`.
- Documented the gap between manual SDD and official Spec Kit in `docs/SDD-DEPLOYMENT.md`.

## 2026-11-04

- Established SSOT references and local deterministic governance checks.
- Registered `ads-automation` in the private Governance registry with `project_root_execution` scope.
