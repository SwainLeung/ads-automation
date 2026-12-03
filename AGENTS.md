---
project: "ads-automation"
type: "local-governed-agent-project"
governance_mode: "project-bridge"
version: "1.1.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# Ads Automation Agent Contract

This project is governed locally through `D:\AI Agent Governance` and `D:\AI Agent Manager`. It keeps no copied governance implementation: this file and `governance/ssot-manifest.json` are bridges to the canonical local sources.

## Start and change workflow

1. Read `README.md`, `VERSIONING.md`, this file, `AGENT.md`, and `governance/SSOT.md`.
2. For every non-trivial change, run the Agent Manager route preparation:
   `D:\AI sites\.venv\Scripts\python.exe D:\AI Agent Manager\scripts\agent-manager.py adapter prepare --task "<task>"`
3. Run `py -3.14 scripts/governance_check.py` before handoff, then `scripts/verify.ps1` for engine changes.
4. Keep run traces, checkpoints, feedback and private runtime state under ignored `.agent-manager/` or `.governance/` only.

## Authority and safety boundary

- `src/ads_automation/main.py` is the sole decision-engine implementation.
- `config/settings.json`, `input/`, `output/`, `.agent-manager/` and `.governance/` are local runtime data; never commit credentials, production reports, traces or feedback.
- `demo/` is fictional and must never be mixed with `input/` or used for external execution.
- `DRY_RUN` is the default. `LIVE` remains programmatically disabled until a separately reviewed executor, approval record and reconciliation flow exist.
- Do not copy central governance schemas, agent-manager internals, or AI Sites shared code into this repository. Reference their canonical locations through the SSOT manifest.

## Required review gates

- P0 inventory actions precede all other operations.
- P3 structure creation, brand-term actions and any external write require human approval.
- Guardrail-rejected actions remain audit evidence only; they never enter an execution queue.
- New or reclassified project registrations in `D:\AI Agent Governance` are not created automatically; they require an explicit reviewed registry update.

## Verification

```powershell
py -3.14 scripts/governance_check.py
./scripts/verify.ps1
```
