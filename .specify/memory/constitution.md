# Ads Automation Constitution

Version: 1.0.0
Ratified: 2026-12-03
Last Amended: 2026-12-03

## Core Principles

### I. Safety Before Automation

The engine is `DRY_RUN` by default. `LIVE` execution remains programmatically disabled until a separately reviewed executor, approval record and reconciliation flow exist. Any change that could cause an external write must be P0/P3-reviewed.

### II. Single Source of Truth

`src/ads_automation/main.py` is the only decision engine. Configuration, demo data, and generated output have one owner. Copies are referenced, never silently duplicated.

### III. Specification Before Code

Non-trivial changes start with a specification: user stories, functional requirements, acceptance scenarios, then a plan and tasks. Code without a spec is a draft, not a deliverable.

### IV. Evidence Over Assertion

Every behavior change carries RED→GREEN evidence with test hashes, plus a trace from requirement to task to test. Self-reported completion is not evidence.

### V. Human Approval at Risk Boundaries

P3 structure creation, brand-term actions, budget cap changes, and any external write require explicit human approval. Guardrail-rejected actions remain audit evidence only.

## Quality Gates

- Unit tests must pass on Python 3.11+.
- `scripts/governance_selfcheck.py` must pass for every change package.
- `scripts/sdd_check.py` must pass for every `specs/<feature>/` before implementation.
- A T2 change additionally requires oracle truth, mutation score ≥0.90, and a decision record.

## Governance

This constitution supersedes ad-hoc practice. Amendments require a version bump, a rationale, and a review entry in `governance/CHANGELOG.md`. All plans and tasks are evaluated against these principles.
