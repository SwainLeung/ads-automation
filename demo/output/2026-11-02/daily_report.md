---
version: "1.0.0"
last_modified: "2026-11-02"
cycle: "per-run"
owner: "ads-automation"
---

# SP Ads daily plan - 2026-11-02

- Data window: 2026-09-26 to 2026-10-26 (T-7 attribution cutoff)
- Mode: DRY_RUN
- Actions after guardrails: 16
- By rule: {'R10': 2, 'R03': 2, 'R04': 2, 'R11': 4, 'R12': 1, 'R06': 1, 'R07': 1, 'R08': 3}

## Alerts
- R01 CTR target drift: actual=0.33%, target=1.50%; approval required to recalibrate
- R01 CVR target drift: actual=18.82%, target=10.00%; approval required to recalibrate
- R02 low CTR: listing / price review required; no automated listing change
