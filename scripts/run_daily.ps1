param(
  [string]$Today = (Get-Date -Format 'yyyy-MM-dd'),
  [string]$Mode = 'DRY_RUN'
)
$root = Split-Path -Parent $PSScriptRoot
$config = Join-Path $root 'config\settings.json'
if (-not (Test-Path -LiteralPath $config)) {
  Copy-Item (Join-Path $root 'config\settings.example.json') $config
  Write-Host 'Created config/settings.json. Review it before a production run.' -ForegroundColor Yellow
}
py -3.14 (Join-Path $root 'src\ads_automation\main.py') run --input (Join-Path $root 'input') --output (Join-Path $root 'output') --config $config --today $Today --mode $Mode
