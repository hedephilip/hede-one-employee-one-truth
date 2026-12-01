# One-click start for the Hede prototype.
# Rebuilds the dataset and the page, runs the audit, then opens the demo.
# Usage: pwsh -File .\run_demo.ps1

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "`nHede - One Employee, One Truth" -ForegroundColor Cyan
Write-Host "Rebuilding the demo..." -ForegroundColor DarkGray

Push-Location $here
try {
    python engine.py init
    python engine.py run
    python build_html.py
}
finally {
    Pop-Location
}

$page = Join-Path $here 'Hede_Prototype.html'
if (-not (Test-Path $page)) { throw "Build failed: $page was not created." }

Write-Host "`nOpening the demo. Press Ctrl+C in this window to stop." -ForegroundColor Green
Start-Process $page
