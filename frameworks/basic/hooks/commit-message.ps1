[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$CommitMessageFile
)

$message = (Get-Content -LiteralPath $CommitMessageFile -Raw).Trim()
$pattern = '^\[(FEAT|FIX|DOCS|REFACTOR|TEST|BUILD)\] .+'

if ($message -notmatch $pattern) {
    Write-Error "Commit message must match: [TYPE] concise English subject"
    exit 1
}
