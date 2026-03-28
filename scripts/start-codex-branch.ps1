param(
    [Parameter(Mandatory = $true)]
    [string]$Name,
    [string]$BaseBranch = "main"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$dirty = git status --porcelain
if ($dirty) {
    throw "Working tree has uncommitted changes. Commit or stash them before starting a new branch."
}

$slug = $Name.Trim().ToLower()
$slug = $slug -replace "[^a-z0-9]+", "-"
$slug = $slug.Trim("-")
if (-not $slug) {
    throw "Branch name is empty after normalization."
}

if ($slug.StartsWith("codex/")) {
    $branchName = $slug
} else {
    $branchName = "codex/$slug"
}

git switch $BaseBranch
git switch -c $branchName

Write-Host "Created and switched to '$branchName'."
