param(
    [string]$ConfigPath = (Join-Path $PSScriptRoot "trial-task.yml"),
    [switch]$ConfirmCleanup,
    [switch]$DeepValidation
)

$ErrorActionPreference = "Stop"
$env:PYTHONUTF8 = "1"
$env:PYTHONIOENCODING = "utf-8"

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
$validator = Join-Path $PSScriptRoot "tools\validate_mp4s.py"
$resolver = Join-Path $PSScriptRoot "tools\config_output_root.py"
if (-not (Test-Path -LiteralPath $python)) {
    throw "Project Python environment not found: $python"
}

$configuredRoot = (& $python $resolver --config $ConfigPath | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or -not $configuredRoot) {
    throw "Could not resolve the download path from config: $ConfigPath"
}
$root = (Resolve-Path -LiteralPath $configuredRoot).Path
if (-not (Test-Path -LiteralPath $root -PathType Container)) {
    throw "Configured download root is not a directory: $root"
}

$projectRoot = (Resolve-Path -LiteralPath $PSScriptRoot).Path
$separator = [IO.Path]::DirectorySeparatorChar
$rootPrefix = $root.TrimEnd($separator) + $separator
$projectPrefix = $projectRoot.TrimEnd($separator) + $separator
$driveRoot = [IO.Path]::GetPathRoot($root).TrimEnd($separator)

if ($root.TrimEnd($separator) -eq $driveRoot) {
    throw "Refusing to clean a drive root: $root"
}
if (
    $projectRoot -eq $root -or
    $projectPrefix.StartsWith($rootPrefix, [StringComparison]::OrdinalIgnoreCase) -or
    $rootPrefix.StartsWith($projectPrefix, [StringComparison]::OrdinalIgnoreCase)
) {
    throw "Refusing to clean the project directory, its parent, or its child: $root"
}

$sensitiveRoots = @(
    $HOME,
    [Environment]::GetFolderPath("Desktop"),
    [Environment]::GetFolderPath("MyDocuments"),
    (Join-Path $HOME "Downloads"),
    $env:OneDrive,
    $env:OneDriveConsumer,
    $env:OneDriveCommercial
) | Where-Object { $_ } | ForEach-Object {
    try { (Resolve-Path -LiteralPath $_ -ErrorAction Stop).Path.TrimEnd($separator) } catch { $null }
}
if ($sensitiveRoots -contains $root.TrimEnd($separator)) {
    throw "Refusing to clean a user or sync root. Choose a dedicated subfolder instead: $root"
}

$reparsePoints = @(
    Get-ChildItem -LiteralPath $root -Force -Recurse |
        Where-Object { ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 }
)
if ($reparsePoints.Count -ne 0) {
    throw "Refusing cleanup because the target contains a link/junction/reparse point: $($reparsePoints[0].FullName)"
}

Write-Host "Configured download root:" -ForegroundColor Cyan
Write-Host "  $root"
Write-Host "Step 1/3: validating MP4 files..." -ForegroundColor Cyan
$validatorArgs = @($validator, "--root", $root)
if ($DeepValidation) {
    $validatorArgs += "--deep"
}
& $python @validatorArgs
if ($LASTEXITCODE -ne 0) {
    throw "MP4 validation failed. No cleanup was performed."
}

$prefix = $rootPrefix
$removedFiles = 0
$removedDirs = 0
$nonMp4 = @(
    Get-ChildItem -LiteralPath $root -File -Recurse -Force |
        Where-Object { $_.Extension -ine ".mp4" }
)
$dirsBecomingEmpty = @(
    Get-ChildItem -LiteralPath $root -Directory -Recurse -Force |
        Where-Object {
            -not (
                Get-ChildItem -LiteralPath $_.FullName -File -Recurse -Force |
                    Where-Object { $_.Extension -ieq ".mp4" } |
                    Select-Object -First 1
            )
        }
)

Write-Host "Cleanup preview:" -ForegroundColor Yellow
Write-Host "  Non-MP4 files: $($nonMp4.Count)"
Write-Host "  Directories empty after cleanup: $($dirsBecomingEmpty.Count)"
foreach ($file in ($nonMp4 | Select-Object -First 20)) {
    Write-Host "  DELETE FILE: $($file.FullName)"
}
if ($nonMp4.Count -gt 20) {
    Write-Host "  ...and $($nonMp4.Count - 20) more non-MP4 file(s)."
}
foreach ($dir in ($dirsBecomingEmpty | Select-Object -First 20)) {
    Write-Host "  DELETE DIR WHEN EMPTY: $($dir.FullName)"
}
if ($dirsBecomingEmpty.Count -gt 20) {
    Write-Host "  ...and $($dirsBecomingEmpty.Count - 20) more directory/directories."
}
if (-not $ConfirmCleanup) {
    Write-Host "Preview completed. Nothing was deleted." -ForegroundColor Green
    Write-Host "Check the absolute path above, then re-run with -ConfirmCleanup."
    return
}

Write-Host "Step 2/3: removing non-MP4 files..." -ForegroundColor Cyan
foreach ($file in $nonMp4) {
    $resolved = (Resolve-Path -LiteralPath $file.FullName).Path
    if (-not $resolved.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to remove a file outside the target root: $resolved"
    }
    Remove-Item -LiteralPath $resolved -Force
    $removedFiles++
}

Write-Host "Step 3/3: removing empty directories..." -ForegroundColor Cyan
do {
    $emptyDirs = @(
        Get-ChildItem -LiteralPath $root -Directory -Recurse -Force |
            Sort-Object { $_.FullName.Length } -Descending |
            Where-Object { -not (Get-ChildItem -LiteralPath $_.FullName -Force) }
    )
    foreach ($dir in $emptyDirs) {
        if (-not (Test-Path -LiteralPath $dir.FullName)) {
            continue
        }
        $resolved = (Resolve-Path -LiteralPath $dir.FullName).Path
        if ($resolved -eq $root -or -not $resolved.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
            throw "Refusing to remove a directory outside the target root: $resolved"
        }
        Remove-Item -LiteralPath $resolved -Force
        $removedDirs++
    }
} while ($emptyDirs.Count -gt 0)

$remainingFiles = @(Get-ChildItem -LiteralPath $root -File -Recurse -Force)
$remainingNonMp4 = @($remainingFiles | Where-Object { $_.Extension -ine ".mp4" })
$remainingEmptyDirs = @(
    Get-ChildItem -LiteralPath $root -Directory -Recurse -Force |
        Where-Object { -not (Get-ChildItem -LiteralPath $_.FullName -Force) }
)
if ($remainingNonMp4.Count -ne 0 -or $remainingEmptyDirs.Count -ne 0) {
    throw "Final verification failed: non-MP4=$($remainingNonMp4.Count), emptyDirs=$($remainingEmptyDirs.Count)"
}

[PSCustomObject]@{
    ValidMp4Files = @($remainingFiles | Where-Object { $_.Extension -ieq ".mp4" }).Count
    RemovedNonMp4Files = $removedFiles
    RemovedEmptyDirectories = $removedDirs
    RemainingNonMp4Files = 0
    RemainingEmptyDirectories = 0
} | Format-List