param(
  [ValidateSet('restore','scale')][string]$Event,
  [Parameter(Mandatory=$true)][string[]]$Campaign,
  [string]$Today = (Get-Date -Format 'yyyy-MM-dd')
)
$root = Split-Path -Parent $PSScriptRoot
$config = Join-Path $root 'config\settings.json'
if (-not (Test-Path -LiteralPath $config)) { Copy-Item (Join-Path $root 'config\settings.example.json') $config }
$cliArgs = @('schedule','--config',$config,'--output',(Join-Path $root 'output'),'--today',$Today,'--event',$Event)
foreach ($item in $Campaign) { $cliArgs += @('--campaign',$item) }
& py -3.14 (Join-Path $root 'src\ads_automation\main.py') @cliArgs
