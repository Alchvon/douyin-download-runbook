param(
    [string]$ConfigPath = (Join-Path $PSScriptRoot "trial-task.yml")
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONPATH = $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    throw "Project Python environment not found: $python"
}

Write-Host "A separate Edge window will open. Sign in to Douyin yourself." -ForegroundColor Cyan
Write-Host "After the homepage shows you are signed in, return here and press Enter." -ForegroundColor Yellow
Write-Host "Cookie values stay in local project files and must be cleared after downloading." -ForegroundColor Yellow

Push-Location $PSScriptRoot
try {
    & $python -m tools.edge_cookie_fetcher --config $ConfigPath
    $captureExitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}

if ($captureExitCode -ne 0) {
    throw "Cookie capture failed with exit code $captureExitCode"
}

Write-Host "Temporary cookies were saved locally. Continue with the download, then clear them." -ForegroundColor Green