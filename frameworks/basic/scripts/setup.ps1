[CmdletBinding()]
param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path

Write-Host "gpt-cloud Basic Framework"
Write-Host "Project root: $root"

$requiredDirectories = @(
    ".agents\skills",
    ".codex",
    "docs",
    "scripts"
)

foreach ($directory in $requiredDirectories) {
    $path = Join-Path $root $directory
    if (-not (Test-Path -LiteralPath $path)) {
        New-Item -ItemType Directory -Path $path | Out-Null
        Write-Host "Created: $directory"
    }
}

Write-Host "Setup complete. Run scripts\verify.ps1 next."
