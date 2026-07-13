param(
    [string]$ConfigPath = (Join-Path $PSScriptRoot "trial-task.yml")
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$clearer = Join-Path $PSScriptRoot "tools\clear_douyin_session.py"
& $python $clearer --config $ConfigPath
if ($LASTEXITCODE -ne 0) {
    throw "Douyin session cleanup failed."
}
