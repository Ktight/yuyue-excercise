param(
    [string]$PythonExecutable,
    [switch]$SeedPreviewAccounts,
    [switch]$RotatePreviewPassword,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$venvPython = Join-Path $repositoryRoot '.venv\Scripts\python.exe'
$bundledPython = Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'

function Test-PythonExecutable {
    param([Parameter(Mandatory = $true)][string]$Candidate)
    if (-not (Test-Path -LiteralPath $Candidate -PathType Leaf)) { return $false }
    try {
        & $Candidate --version *> $null
        return $LASTEXITCODE -eq 0
    } catch {
        return $false
    }
}

if ($PythonExecutable) {
    $python = (Resolve-Path -LiteralPath $PythonExecutable -ErrorAction Stop).Path
    if (-not (Test-PythonExecutable $python)) {
        throw "Python executable cannot start: $python"
    }
} elseif (Test-PythonExecutable $venvPython) {
    $python = $venvPython
} elseif (Test-PythonExecutable $bundledPython) {
    $python = $bundledPython
    $sitePackages = Join-Path $repositoryRoot '.venv\Lib\site-packages'
    if (-not (Test-Path -LiteralPath $sitePackages -PathType Container)) {
        throw "Repository venv packages are missing: $sitePackages"
    }
    $env:PYTHONPATH = "$repositoryRoot;$sitePackages"
    Write-Warning "Repository .venv interpreter is broken; using bundled Python without rebuilding or modifying .venv."
} else {
    throw "No working Python found. Pass -PythonExecutable or repair .venv explicitly."
}

$manage = Join-Path $repositoryRoot 'backend\manage.py'
& $python $manage check
if ($LASTEXITCODE -ne 0) { throw 'Django system check failed.' }
& $python $manage migrate --noinput
if ($LASTEXITCODE -ne 0) { throw 'Django migration failed.' }

if ($SeedPreviewAccounts -or $RotatePreviewPassword) {
    $seedArguments = @($manage, 'seed_preview_accounts')
    if ($RotatePreviewPassword) { $seedArguments += '--rotate-password' }
    & $python @seedArguments
    if ($LASTEXITCODE -ne 0) { throw 'Preview account initialization failed.' }
}

if ($CheckOnly) {
    Write-Output "Local preview preflight passed with: $python"
    exit 0
}

Write-Output 'NewYoga backend: http://127.0.0.1:8000/'
& $python $manage runserver 127.0.0.1:8000 --noreload
if ($LASTEXITCODE -ne 0) { throw 'Django development server stopped with an error.' }
