---
version: "1.0.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Project Scripts

Scripts orchestrate local runs, demo generation, dashboard export and deterministic governance checks. They do not contain secrets or make live Amazon Ads changes.

`governance_check.py` also verifies the root release-document system (`README.md`, `CHANGELOG.md`, `CHECKLIST.md`, `VERSIONING.md`) before a governed handoff.
