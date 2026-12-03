# Feature Specification: Duplicate Inventory SKU Rejection

**Feature Branch**: `001-duplicate-sku`
**Created**: 2026-12-03
**Status**: Implemented
**Input**: Prevent `validate()` from silently accepting duplicate inventory snapshots for one SKU.

## User Scenarios & Testing

### User Story 1 - Reject ambiguous inventory input (Priority: P1)

As an ads operator, I need the validator to reject duplicate inventory rows for the same SKU so that planning cannot silently use the last row and pause the wrong stock state.

**Why this priority**: Duplicate snapshots make every downstream inventory decision (R10 pause/reduce) ambiguous; it is a data-integrity gate.

**Independent Test**: Build reports with two inventory rows for SKU `s`; `validate()` returns an error containing `duplicate`.

**Acceptance Scenarios**:

1. **Given** inventory has two rows with `sku=s`, **When** `validate(reports)` runs, **Then** it returns an error containing `duplicate sku`.
2. **Given** inventory has one row per SKU, **When** `validate(reports)` runs, **Then** no duplicate error is returned.

### Edge Cases

- Empty `sku` values are ignored, not counted as duplicates.
- Missing required columns still produce the existing column errors.
- A duplicate error must not be swallowed by the date-validation loop.

## Requirements

### Functional Requirements

- **FR-001**: `validate()` MUST report `duplicate sku` when the inventory section contains more than one row for a non-empty SKU.
- **FR-002**: `validate()` MUST preserve existing column and date checks.
- **FR-003**: The error MUST remain a validation error; `plan()` MUST NOT run on invalid reports.

### Key Entities

- **Inventory snapshot**: one row per SKU, with `status`, `available`, `snapshot_date`.
- **Validation report**: list of human-readable errors returned to the caller.

## Success Criteria

### Measurable Outcomes

- **SC-001**: The duplicate-SKU test fails before the change and passes after it (RED→GREEN evidence).
- **SC-002**: All existing engine tests still pass; total suite is 9+ tests.
- **SC-003**: The change package `governance/changes/PILOT-ADS-001` remains consistent with this spec.

## Assumptions

- Inputs are demo data; no live Amazon Ads API call is involved.
- Duplicate detection is scoped to `inventory`; other sections keep current behavior.
