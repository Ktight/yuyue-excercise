param(
    [string]$PythonExecutable,
    [string]$DatabaseUrl,
    [string]$BaseTemp
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$phasePython = Join-Path $repositoryRoot '.scratch\phase13-venv\Scripts\python.exe'
$venvPython = Join-Path $repositoryRoot '.venv\Scripts\python.exe'
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
$extraSitePackages = $null

function Test-Python {
    param([Parameter(Mandatory = $true)][string]$Candidate)
    if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) { return $false }
    & $Candidate --version *> $null
    return $LASTEXITCODE -eq 0
}

function Invoke-Checked {
    param([Parameter(Mandatory = $true)][string[]]$Arguments)
    & $python @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed ($LASTEXITCODE): $python $($Arguments -join ' ')"
    }
}

if ($PythonExecutable) {
    $python = (Resolve-Path -LiteralPath $PythonExecutable -ErrorAction Stop).Path
} elseif (Test-Python $phasePython) {
    $python = $phasePython
} elseif (Test-Python $venvPython) {
    $python = $venvPython
} elseif (Test-Python $bundledPython) {
    $python = $bundledPython
    $extraSitePackages = Join-Path $repositoryRoot '.venv\Lib\site-packages'
} else {
    throw 'No working Python found. Pass -PythonExecutable with requirements/dev.txt installed.'
}

if (-not (Test-Python $python)) {
    throw "Python executable cannot start: $python"
}

$pythonPathParts = @((Join-Path $repositoryRoot 'backend'))
if ($extraSitePackages) { $pythonPathParts += $extraSitePackages }
$env:PYTHONPATH = $pythonPathParts -join ';'
if ($DatabaseUrl) {
    $env:DJANGO_DATABASE_URL = $DatabaseUrl
} else {
    Remove-Item Env:DJANGO_DATABASE_URL -ErrorAction SilentlyContinue
}
$manage = Join-Path $repositoryRoot 'backend\manage.py'
$baseTempPath = if ($BaseTemp) {
    $BaseTemp
} else {
    Join-Path $repositoryRoot ('.scratch\pytest-phase13-core-' + [guid]::NewGuid().ToString('N'))
}

Invoke-Checked @($manage, 'check')
Invoke-Checked @($manage, 'makemigrations', '--check', '--dry-run')
Invoke-Checked @(
    '-m', 'pytest',
    (Join-Path $repositoryRoot 'backend\tests\test_v2_jwt_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_organization_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_student_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_scheduling_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_class_record_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_training_plan_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_feedback_report_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_student_journey_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_v2_performance_budget.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_production_settings_contract.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_deployment_contract.py'),
    '-q', '--tb=short', "--basetemp=$baseTempPath"
)

Write-Output "phase13_core=passed"
Write-Output "python=$python"
Write-Output "database=$(if ($DatabaseUrl) { 'postgresql' } else { 'sqlite' })"
Write-Output "basetemp=$baseTempPath"
