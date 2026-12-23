$local = Join-Path (Split-Path $PSScriptRoot -Parent) '.venv-multisensor\Scripts\python.exe'
if (Test-Path $local) { return $local }
if (Get-Command py -ErrorAction SilentlyContinue) {
    $resolved = & py -3 -c "import sys; print(sys.executable)"
    if ($LASTEXITCODE -eq 0 -and (Test-Path $resolved)) { return $resolved }
}
if (Get-Command python -ErrorAction SilentlyContinue) {
    $resolved = & python -c "import sys; print(sys.executable)"
    if ($LASTEXITCODE -eq 0 -and (Test-Path $resolved)) { return $resolved }
}
throw 'Python 3 est requis pour la simulation.'
