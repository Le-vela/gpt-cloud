$ErrorActionPreference = "Stop"
$root = git rev-parse --show-toplevel

if ($LASTEXITCODE -ne 0) {
    Write-Error "Not inside a Git repository."
    exit 1
}

& (Join-Path $root "scripts\check-secrets.ps1") -ProjectRoot $root

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

Write-Host "Pre-commit checks passed."
