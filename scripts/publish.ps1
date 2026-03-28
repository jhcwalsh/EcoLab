param(
    [string]$Message
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $repoRoot

$branch = git rev-parse --abbrev-ref HEAD
if (-not $branch -or $branch -eq "HEAD") {
    throw "Could not determine the current branch."
}

$status = git status --porcelain
if (-not $Message) {
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm"
    $Message = "Update $timestamp"
}

if ($status) {
    git add .
    git commit -m $Message
} else {
    Write-Host "Working tree is clean. Skipping commit."
}

$upstream = git rev-parse --abbrev-ref --symbolic-full-name "@{u}" 2>$null
if ($LASTEXITCODE -ne 0 -or -not $upstream) {
    git push -u origin $branch
} else {
    git push
}

Write-Host "Published branch '$branch'."
