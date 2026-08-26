param(
    [string]$AlertId = "ALERT-071-002"
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $ProjectRoot "..\.venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    $Python = "python"
}

Set-Location $ProjectRoot
& $Python .\run_demo.py --alert-id $AlertId
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

& $Python .\scripts\run_e2e.py --alert-id $AlertId
exit $LASTEXITCODE
