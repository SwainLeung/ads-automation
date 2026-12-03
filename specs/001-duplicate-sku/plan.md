# Implementation Plan: Duplicate Inventory SKU Rejection

**Branch**: `001-duplicate-sku` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

## Summary

Add a duplicate-SKU guard to `validate()` in `src/ads_automation/main.py`, before planning consumes inventory. The guard is a pure Python check over the `inventory` section; no API, schema, or configuration change.

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: standard library only (`re`, `csv`, `json`, `unittest`)
**Storage**: CSV input under `input/`; generated JSON under `output/`
**Testing**: `python -m unittest discover -s tests -v`
**Target Platform**: local Windows/Linux CLI; GitHub Actions on Ubuntu
**Project Type**: single-project CLI engine
**Performance Goals**: validation stays O(n) and adds no measurable time to the 10-test suite
**Constraints**: `DRY_RUN` only; no live ads mutation; no new config keys
**Scale/Scope**: one function, one guard, one test

## Constitution Check

| Principle | Gate | Status |
|---|---|---|
| Safety Before Automation | No live write; DRY_RUN preserved | PASS |
| Single Source of Truth | Only `main.py` validation changes | PASS |
| Specification Before Code | spec.md + this plan + tasks.md exist | PASS |
| Evidence Over Assertion | RED→GREEN evidence in `governance/changes/PILOT-ADS-001/evidence/tdd.json` | PASS |
| Human Approval at Risk Boundaries | No P3/brand/external write touched | PASS |

## Project Structure

### Documentation (this feature)

```text
specs/001-duplicate-sku/
  spec.md
  plan.md
  tasks.md
  checklists/requirements.md
```

### Source Code

```text
src/ads_automation/main.py      # validate(): duplicate SKU guard
tests/test_engine.py            # test_duplicate_inventory_sku_is_rejected
governance/changes/PILOT-ADS-001/  # machine-checked change package
```

## Phase 0: Research

- **Decision**: reject duplicates in `validate()` rather than `plan()`.
  **Rationale**: validation is the single entry point for all reports; failing early prevents ambiguous actions.
- **Decision**: ignore empty SKU values.
  **Rationale**: empty rows are a column/format issue, already covered by required-field checks.
- **Decision**: keep the error message `duplicate sku <values>`.
  **Rationale**: deterministic and testable.

## Phase 1: Design

- **Data model**: no schema change; `reports["inventory"]` remains a list of dicts.
- **Contract**: `validate(reports) -> list[str]`; new error string starts with `inventory: duplicate sku`.
- **Failure behavior**: caller receives a non-empty error list; `plan()` is not invoked by the runner when validation fails.

## Complexity Tracking

No constitution violations. No new dependency, configuration, or migration.
