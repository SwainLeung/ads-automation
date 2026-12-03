$root = Split-Path -Parent $PSScriptRoot
py -3.14 -m unittest discover -s (Join-Path $root 'tests') -v
