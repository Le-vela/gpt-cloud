[CmdletBinding()]
param(
    [string]$ProjectRoot = (Get-Location).Path
)

$ErrorActionPreference = "Stop"
$root = (Resolve-Path -LiteralPath $ProjectRoot).Path
$patterns = @(
    "-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----",
    "(?i)(api[_-]?key|secret|access[_-]?token|private[_-]?key)\s*[:=]\s*['""][^'""]{8,}['""]"
)

$excludedDirectories = @(
    ".git",
    "node_modules",
    "Library",
    "Intermediate",
    "DerivedDataCache",
    "Binaries",
    "Build",
    "Builds"
)

$files = Get-ChildItem -LiteralPath $root -Recurse -File -ErrorAction SilentlyContinue |
    Where-Object {
        $fullName = $_.FullName
        -not ($excludedDirectories | Where-Object {
            $fullName -match "[\\/]$([regex]::Escape($_))[\\/]"
        })
    }

$matches = $files | Select-String -Pattern $patterns -ErrorAction SilentlyContinue

if ($matches) {
    $matches | Select-Object Path,LineNumber,Line
    Write-Error "Potential secrets detected. Review before committing."
    exit 1
}

Write-Host "No obvious secrets detected."
