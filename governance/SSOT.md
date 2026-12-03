---
version: "1.0.0"
last_modified: "2026-11-04"
cycle: "per-change"
owner: "ads-automation"
---

# SSOT and Governance Bridge

## Canonical ownership

| Concern | Canonical source | Project bridge / consumer |
|---|---|---|
| Local governance policy and state schema | `D:\AI Agent Governance` | `governance/ssot-manifest.json` |
| Agent routing, traces and reversible feedback | `D:\AI Agent Manager` | Agent Manager adapter preparation + `.agent-manager/` |
| Shared-code / non-duplication discipline | `D:\AI sites\AGENTS.md` | This project references external policy; no shared code is copied here |
| Amazon SP decision rules | `AGENT.md` | `src/ads_automation/main.py` |
| Runtime settings | `config/settings.json` | Daily and schedule scripts |
| Dashboard payload | `actions.json`, `validation.json`, `daily_report.md` | `scripts/export_dashboard.py` |

## Local state classification

- **Source-controlled contract:** `AGENTS.md`, `AGENT.md`, `WORKFLOW.md`, `governance/`, code and example configuration.
- **Private runtime:** `.agent-manager/`, `.governance/`, real `input/`, real `output/`, credentials and API material.
- **Fictional-only:** `demo/`; it exists to exercise the operation dashboard and is never an external-execution input.

## Central registration

The project is registered in the private AI Agent Governance root registry as `ads-automation`, with `project_root_execution` scope. The initial startup context is stored only in the Governance private runtime. Registry changes remain approval-gated; before every project start or context switch, use the governance-root preflight to refresh a startup context.

## Change evidence

Every non-trivial project change must retain: the Agent Manager preparation trace, `scripts/governance_check.py` output, relevant unit-test evidence, and any residual risk / human follow-up item. Do not record credentials, prompts, production data or executable API tokens in project artifacts.
