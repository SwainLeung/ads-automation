---
version: "1.1.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Versioning and Documentation Release Process

## Version scheme

The project uses `MAJOR.MINOR.PATCH`:

- **MAJOR** - incompatible input/output contracts, rule semantics, safety boundaries, or dashboard review flow.
- **MINOR** - backward-compatible rules, reports, dashboard capabilities, governance integration or documentation systems.
- **PATCH** - backward-compatible fixes, threshold corrections, tests, copy and visual fixes.

Pre-`LIVE` releases remain local operational releases. A version never implies that Amazon Ads external execution is enabled.

## Change-to-document matrix

| Change type | Required updates |
|---|---|
| Rule, threshold, guardrail or action schema | `AGENT.md`, `WORKFLOW.md`, `CHANGELOG.md`, tests |
| CSV input / output / data-model change | `README.md`, `WORKFLOW.md`, dashboard exporter if relevant, tests |
| Dashboard or Operation sequencing change | `README.md`, `WORKFLOW.md`, `CHANGELOG.md`, demo evidence |
| Authority, SSOT, approval or governance change | `AGENTS.md`, `governance/SSOT.md`, `STATUS.json`, `CHANGELOG.md` |
| Bug or implementation-only change | `CHANGELOG.md` and relevant tests; update other docs only if behavior changes |

## Release procedure

1. Work under `CHANGELOG.md` → `Unreleased` while the change is in progress.
2. Run project governance checks, focused tests and the strict Agent Manager change-governance check.
3. Select the semantic version using the rules above.
4. Move completed `Unreleased` notes to `## [x.y.z] - YYYY-MM-DD`; retain genuinely future work in `Unreleased`.
5. Update the root document front matter (`README.md`, `CHANGELOG.md`, `CHECKLIST.md`, this file) and `STATUS.json` metrics/evidence.
6. Record remaining risks or required human follow-up in `CHECKLIST.md`; do not mark external execution ready without the required approvals.

## Current baseline

`v1.1.0` establishes the governed local-operation baseline: documented I/O, deterministic planning, auditable Operation Dashboard, virtual demo data, local SSOT bridge and central project registration.
