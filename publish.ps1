# Publish Hede to GitHub and turn on Pages.
# Run once from this folder:  pwsh -File .\publish.ps1
# Requires: git and gh (both installed). You will be asked to log in to GitHub once.

$ErrorActionPreference = 'Stop'
$repoName = 'hede-one-employee-one-truth'
$branch   = 'main'

Write-Host "`nHede — publish to GitHub" -ForegroundColor Cyan

# 1. Authentication -----------------------------------------------------------
gh auth status 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "`nYou are not logged in to GitHub." -ForegroundColor Yellow
    Write-Host "A browser window will open. Approve the login, then come back here." -ForegroundColor Yellow
    gh auth login --web --git-protocol https
    if ($LASTEXITCODE -ne 0) { throw "Login did not complete. Nothing was published." }
}

$login = (gh api user --jq .login)
Write-Host "Logged in as: $login" -ForegroundColor Green

# 2. Local commit -------------------------------------------------------------
if (-not (Test-Path .git)) {
    git init -b $branch | Out-Null
    git config user.name  $login
    git config user.email "$login@users.noreply.github.com"
}
git add -A
git commit -m "Hede — One Employee, One Truth: offline prototype and reference engine" 2>$null
Write-Host "Committed locally." -ForegroundColor Green

# 3. Create the repository and push -------------------------------------------
$exists = $false
try { gh repo view "$login/$repoName" 2>$null | Out-Null; $exists = $true } catch { $exists = $false }

if ($exists) {
    Write-Host "Repository already exists — pushing updates." -ForegroundColor Yellow
    git remote remove origin 2>$null
    git remote add origin "https://github.com/$login/$repoName.git"
    git push -u origin $branch
} else {
    gh repo create $repoName --public --source . --remote origin --push `
        --description "One Employee, One Truth — Hede. Read-only reconciliation engine and offline steward-workspace demo."
}

# 4. GitHub Pages -------------------------------------------------------------
try {
    gh api -X POST "repos/$login/$repoName/pages" -f "source[branch]=$branch" -f "source[path]=/" | Out-Null
    Write-Host "GitHub Pages enabled." -ForegroundColor Green
} catch {
    Write-Host "Pages may already be enabled, or needs one click in Settings → Pages." -ForegroundColor Yellow
}

# 5. Result -------------------------------------------------------------------
$url = "https://$login.github.io/$repoName/"
Write-Host "`nRepository: https://github.com/$login/$repoName" -ForegroundColor Cyan
Write-Host "Live demo:  $url" -ForegroundColor Cyan
Write-Host "`nThe live URL can take 1-2 minutes to come up the first time." -ForegroundColor DarkGray
Start-Process $url
