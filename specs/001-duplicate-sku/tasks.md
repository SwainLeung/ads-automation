# Tasks: Duplicate Inventory SKU Rejection

**Input**: [spec.md](spec.md) / [plan.md](plan.md)
**Status**: Complete

## Phase 1: Setup

- [x] T001 Confirm the spec, plan, and constitution are present under `.specify/memory/constitution.md` and `specs/001-duplicate-sku/`.

## Phase 2: Test First (RED)

- [x] T002 Add `test_duplicate_inventory_sku_is_rejected` to `tests/test_engine.py`, asserting `validate()` reports `duplicate`.
- [x] T003 Run `python -m unittest discover -s tests -v` and record the failing run (RED) in `governance/changes/PILOT-ADS-001/evidence/tdd.json`.

## Phase 3: Implementation (GREEN)

- [x] T004 Add the duplicate-SKU guard to `validate()` in `src/ads_automation/main.py` (FR-001, FR-002).
- [x] T005 Re-run the suite and record the passing run (GREEN) with the same test hash (FR-003).

## Phase 4: Governance and CI

- [x] T006 Update `governance/changes/PILOT-ADS-001` spec/trace/evidence to match the implementation.
- [x] T007 Add `scripts/governance_selfcheck.py` coverage for packages and TDD hashes.
- [x] T008 Add `scripts/sdd_check.py` and run it in CI alongside unit tests.

## Phase 5: Polish

- [x] T009 Verify `governance_selfcheck.py` and `sdd_check.py` pass locally and in GitHub Actions.
- [x] T010 Record the feature in `governance/CHANGELOG.md` and update the method-stack maturity table.

## Dependencies

- T002 depends on T001.
- T004 depends on T003 (observed RED).
- T005 depends on T004.
- T008 depends on T001–T005.
