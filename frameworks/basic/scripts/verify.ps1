[CmdletBinding()]
param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$failures = [System.Collections.Generic.List[string]]::new()

$requiredFiles = @(
    "AGENTS.md",
    ".gitignore",
    ".codex\config.toml"
)

foreach ($file in $requiredFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $file))) {
        $failures.Add("Missing required file: $file")
    }
}

if (Test-Path -LiteralPath (Join-Path $root ".git")) {
    git -C $root status --short
    if ($LASTEXITCODE -ne 0) {
        $failures.Add("Git status failed.")
    }
} else {
    Write-Warning "Git repository not initialized."
}

if ($failures.Count -gt 0) {
    $failures | ForEach-Object { Write-Error $_ }
    exit 1
}

Write-Host "Basic framework verification passed."
