param([string]$Today = '2026-11-02')
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
  py -3.14 scripts/generate_demo_data.py --root demo --today $Today
  py -3.14 src/ads_automation/main.py run --input demo/input --output demo/output --config demo/settings.json --today $Today --mode DRY_RUN
  py -3.14 scripts/export_dashboard.py --run (Join-Path $root "demo/output/$Today") --template web/agent_decision_center.html --destination demo/operation_dashboard_demo.html
} finally { Pop-Location }
