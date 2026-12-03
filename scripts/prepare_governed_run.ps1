param([Parameter(Mandatory=$true)][string]$Task)
$root = Split-Path -Parent $PSScriptRoot
Push-Location $root
try {
  py -3.14 scripts/governance_check.py
  & 'D:\AI sites\.venv\Scripts\python.exe' 'D:\AI Agent Manager\scripts\agent-manager.py' adapter prepare --task $Task
} finally { Pop-Location }
