param(
    [string]$ProjectRoot = 'D:\yuyue',
    [string]$Python = 'D:\yuyue\backend\venv\Scripts\python.exe',
    [int]$Port = 8000,
    [switch]$SkipSeed
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Python venv not found at $Python"
}

$env:TEMP = Join-Path $ProjectRoot '.tmp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue

Push-Location (Join-Path $ProjectRoot 'backend')
try {
    if (-not $SkipSeed) {
        Write-Host '== seed demo data =='
        & $Python manage.py seed_demo_data --settings=config.settings.dev
    }

    Write-Host '== verify demo handoff =='
    & $Python manage.py verify_demo_handoff --settings=config.settings.dev

    Write-Host '== UAT smoke chain =='
    & $Python manage.py verify_uat_smoke --settings=config.settings.dev

    Write-Host ''
    Write-Host "Start frontend integration against: http://127.0.0.1:$Port/api/"
    Write-Host 'Press Ctrl+C to stop the dev server.'
    Write-Host ''

    & $Python manage.py runserver "127.0.0.1:$Port" --settings=config.settings.dev
}
finally {
    Pop-Location
}
