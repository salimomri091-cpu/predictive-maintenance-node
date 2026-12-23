# Start the existing supervision stack. Use -Simulation to also start synthetic data.
param([switch]$Simulation)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Push-Location $PSScriptRoot
try {
    docker compose up -d
    if ($LASTEXITCODE -ne 0) { throw 'Docker Compose a échoué.' }
} finally { Pop-Location }
if ($Simulation) {
    $python = & (Join-Path $root 'simulation\resolve-python.ps1')
    $scripts = @('simulate.py', 'grafana_bridge.py')
    foreach ($script in $scripts) {
        $path = Join-Path $root "simulation\$script"
        $running = Get-CimInstance Win32_Process | Where-Object {
            $_.Name -like 'python*.exe' -and $_.CommandLine -and $_.CommandLine.Contains($path)
        }
        if (-not $running) {
            Start-Process -FilePath $python -ArgumentList ('"' + $path + '"') -WindowStyle Hidden `
                -RedirectStandardOutput (Join-Path $root "simulation\$script.log") `
                -RedirectStandardError (Join-Path $root "simulation\$script.error.log")
        }
    }
}
Write-Output 'Grafana : http://localhost:3000/d/pm-node'
