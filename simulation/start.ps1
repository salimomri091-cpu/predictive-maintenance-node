$ErrorActionPreference = 'Stop'
$uri = 'http://127.0.0.1:8765'
try { $null = Invoke-RestMethod "$uri/api/state" -TimeoutSec 2; Write-Output "Simulation d?j? active : $uri"; return } catch {}
$python = & (Join-Path $PSScriptRoot 'resolve-python.ps1')
$script = Join-Path $PSScriptRoot 'simulate.py'
Start-Process -FilePath $python -ArgumentList ('"' + $script + '"') -WindowStyle Hidden -RedirectStandardOutput (Join-Path $PSScriptRoot 'simulation.log') -RedirectStandardError (Join-Path $PSScriptRoot 'simulation-error.log')
Write-Output "Simulation lanc?e : $uri"
