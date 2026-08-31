param(
    [Parameter(Mandatory = $true)]
    [string]$BootstrapPython,
    [string]$DatabaseUrl,
    [string]$RequirementsPath
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)][string]$Executable,
        [Parameter(Mandatory = $true)][string[]]$Arguments
    )
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed ($LASTEXITCODE): $Executable $($Arguments -join ' ')"
    }
}

function Normalize-PackageName {
    param([Parameter(Mandatory = $true)][string]$Name)
    return (($Name.ToLowerInvariant()) -replace '[-_.]+', '-')
}

function Read-ExactPins {
    param(
        [Parameter(Mandatory = $true)][string[]]$Lines,
        [Parameter(Mandatory = $true)][string]$Source
    )
    $pins = @{}
    foreach ($rawLine in $Lines) {
        $line = $rawLine.Trim()
        if (-not $line -or $line.StartsWith('#')) { continue }
        if ($line -notmatch '^([A-Za-z0-9](?:[A-Za-z0-9_.-]*[A-Za-z0-9])?)==([0-9]+(?:\.[0-9]+)*(?:(?:a|b|rc)[0-9]+)?(?:\.post[0-9]+)?(?:\.dev[0-9]+)?(?:\+[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*)?)$') {
            throw "$Source contains a non-exact or unsupported requirement: $line"
        }
        $name = Normalize-PackageName $Matches[1]
        if ($pins.ContainsKey($name)) { throw "$Source contains duplicate package: $name" }
        $pins[$name] = $Matches[2]
    }
    return $pins
}

$resolvedBootstrap = (Resolve-Path -LiteralPath $BootstrapPython -ErrorAction Stop).Path
if (-not (Test-Path -LiteralPath $resolvedBootstrap -PathType Leaf)) {
    throw "Bundled CPython missing: $BootstrapPython"
}
$version = (& $resolvedBootstrap --version 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $version -notmatch '^Python 3\.12\.') {
    throw "Expected bundled CPython 3.12, got: $version"
}

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$requirementsPath = if ($PSBoundParameters.ContainsKey('RequirementsPath')) {
    (Resolve-Path -LiteralPath $RequirementsPath -ErrorAction Stop).Path
} else {
    Join-Path $repositoryRoot 'requirements\resolved.txt'
}
$managePath = Join-Path $repositoryRoot 'backend\manage.py'
$testPaths = @(
    (Join-Path $repositoryRoot 'backend\tests\test_openapi_core_resources.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_openapi_scheduling_training.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_openapi_artifact.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_course_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_training_plan_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_training_record_api.py'),
    (Join-Path $repositoryRoot 'backend\tests\test_training_media_api.py')
)
$artifactPath = Join-Path $repositoryRoot 'openapi\backend-v1.json'
# Security boundary: validate the complete lock before creating a venv or invoking pip.
$expectedPins = Read-ExactPins (Get-Content -LiteralPath $requirementsPath) 'requirements/resolved.txt'
$taskRoot = Join-Path $env:TEMP ("newyoga-task46-" + [guid]::NewGuid().ToString('N'))
$venvPath = Join-Path $taskRoot 'venv'
$schemaA = Join-Path $taskRoot 'schema-a.json'
$schemaB = Join-Path $taskRoot 'schema-b.json'
$previousDatabaseUrl = [Environment]::GetEnvironmentVariable('DJANGO_DATABASE_URL', 'Process')
$verificationFailure = $null

try {
    New-Item -ItemType Directory -Path $taskRoot | Out-Null
    Invoke-Checked $resolvedBootstrap @('-m', 'venv', $venvPath)
    $python = Join-Path $venvPath 'Scripts\python.exe'
    Invoke-Checked $python @('-m', 'pip', 'install', '-r', $requirementsPath)
    Invoke-Checked $python @('-m', 'pip', 'check')

    $freezeLines = @(& $python -m pip freeze)
    if ($LASTEXITCODE -ne 0) { throw 'pip freeze failed' }
    $actualPins = Read-ExactPins $freezeLines 'pip freeze'
    $expectedPairs = @($expectedPins.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)==$($_.Value)" })
    $actualPairs = @($actualPins.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)==$($_.Value)" })
    $pinDifference = @(Compare-Object -ReferenceObject $expectedPairs -DifferenceObject $actualPairs)
    if ($pinDifference.Count -ne 0) {
        throw "Installed package set differs from lock:`n$($pinDifference | Out-String)"
    }

    Invoke-Checked $python @('-c', 'import django, rest_framework, drf_spectacular; print(django.get_version(), rest_framework.VERSION, drf_spectacular.__version__)')
    if ($PSBoundParameters.ContainsKey('DatabaseUrl')) {
        [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $DatabaseUrl, 'Process')
    } else {
        [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $null, 'Process')
    }
    Invoke-Checked $python @($managePath, 'check')
    $pytestArguments = @('-m', 'pytest') + $testPaths + @('-q', '-p', 'no:cacheprovider')
    Invoke-Checked $python $pytestArguments
    Invoke-Checked $python @($managePath, 'spectacular', '--urlconf', 'config.v1_urls', '--validate', '--format', 'openapi-json', '--file', $schemaA)
    Invoke-Checked $python @($managePath, 'spectacular', '--urlconf', 'config.v1_urls', '--validate', '--format', 'openapi-json', '--file', $schemaB)

    $hashA = (Get-FileHash -LiteralPath $schemaA -Algorithm SHA256).Hash
    $hashB = (Get-FileHash -LiteralPath $schemaB -Algorithm SHA256).Hash
    if ($hashA -ne $hashB) { throw "Schema SHA256 differs: $hashA != $hashB" }
    $bytesA = [IO.File]::ReadAllBytes($schemaA)
    $bytesB = [IO.File]::ReadAllBytes($schemaB)
    if ($bytesA.Length -ne $bytesB.Length -or [Convert]::ToBase64String($bytesA) -cne [Convert]::ToBase64String($bytesB)) {
        throw 'Schema byte comparison failed'
    }
    $artifactBytes = [IO.File]::ReadAllBytes($artifactPath)
    if ($bytesA.Length -ne $artifactBytes.Length -or [Convert]::ToBase64String($bytesA) -cne [Convert]::ToBase64String($artifactBytes)) {
        throw 'Generated schema differs from openapi/backend-v1.json'
    }
    Write-Output "bootstrap=$version"
    Write-Output "locked_packages=$($expectedPins.Count)"
    Write-Output "schema_sha256=$hashA"
} catch {
    $verificationFailure = $_
} finally {
    [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $previousDatabaseUrl, 'Process')
    if (Test-Path -LiteralPath $taskRoot) {
        Remove-Item -LiteralPath $taskRoot -Recurse -Force
    }
    if (Test-Path -LiteralPath $taskRoot) {
        throw "Cleanup failed: $taskRoot"
    }
}

if ($null -ne $verificationFailure) { throw $verificationFailure }
