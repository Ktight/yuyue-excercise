param(
    [Parameter(Mandatory = $true)][string]$BootstrapPython,
    [Parameter(Mandatory = $true)][ValidateSet('sqlite', 'postgres')][string]$Database,
    [string]$RequirementsPath,
    [switch]$FailAfterDatabaseCreate
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

function Invoke-Checked([string]$Executable, [string[]]$Arguments) {
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed ($LASTEXITCODE): $Executable $($Arguments -join ' ')"
    }
}

function Normalize-PackageName([string]$Name) {
    return (($Name.ToLowerInvariant()) -replace '[-_.]+', '-')
}

function Read-ExactPins([string[]]$Lines, [string]$Source) {
    $pins = @{}
    foreach ($raw in $Lines) {
        $line = $raw.Trim()
        if (-not $line -or $line.StartsWith('#')) { continue }
        if ($line -notmatch '^([A-Za-z0-9](?:[A-Za-z0-9_.-]*[A-Za-z0-9])?)==([0-9]+(?:\.[0-9]+)*(?:(?:a|b|rc)[0-9]+)?(?:\.post[0-9]+)?(?:\.dev[0-9]+)?(?:\+[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*)?)$') {
            throw "$Source contains unsupported requirement: $line"
        }
        $name = Normalize-PackageName $Matches[1]
        if ($pins.ContainsKey($name)) { throw "$Source contains duplicate package: $name" }
        $pins[$name] = $Matches[2]
    }
    return $pins
}

function Remove-PostgresDatabase([string]$Name) {
    if ($Name -notmatch '^(test_)?ny47_[a-f0-9]{32}_newyoga$') { throw "Unsafe PostgreSQL database name: $Name" }
    Invoke-Checked 'docker' @('compose', 'exec', '-T', 'postgres', 'psql', '-U', 'newyoga', '-d', 'postgres', '-v', 'ON_ERROR_STOP=1', '-c', "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$Name' AND pid <> pg_backend_pid();")
    Invoke-Checked 'docker' @('compose', 'exec', '-T', 'postgres', 'dropdb', '-U', 'newyoga', '--if-exists', $Name)
    $count = (& docker compose exec -T postgres psql -U newyoga -d postgres -tA -v ON_ERROR_STOP=1 -c "SELECT count(*) FROM pg_database WHERE datname = '$Name';" | Out-String).Trim()
    if ($LASTEXITCODE -ne 0 -or $count -ne '0') { throw "PostgreSQL database remains: $Name (count=$count)" }
}

function Get-FileFingerprint([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return 'absent' }
    $item = Get-Item -LiteralPath $Path
    $hash = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
    return "present|$($item.Length)|$($item.LastWriteTimeUtc.Ticks)|$hash"
}

$bootstrap = (Resolve-Path -LiteralPath $BootstrapPython -ErrorAction Stop).Path
$bootstrapVersion = (& $bootstrap --version 2>&1 | Out-String).Trim()
if ($LASTEXITCODE -ne 0 -or $bootstrapVersion -notmatch '^Python 3\.12\.') {
    throw "Expected bundled CPython 3.12, got: $bootstrapVersion"
}
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$requirements = if ($RequirementsPath) {
    (Resolve-Path -LiteralPath $RequirementsPath -ErrorAction Stop).Path
} else {
    Join-Path $repo 'requirements\resolved.txt'
}
$expectedPins = Read-ExactPins (Get-Content -LiteralPath $requirements) $requirements
if ($expectedPins.Count -eq 0) { throw 'The resolved lock must contain at least one exact package pin' }
$taskRoot = Join-Path $env:TEMP ("newyoga-task47-suite-" + [guid]::NewGuid().ToString('N'))
$venv = Join-Path $taskRoot 'venv'
$sqlitePath = Join-Path $taskRoot 'db.sqlite3'
$pgName = "ny47_$([guid]::NewGuid().ToString('N'))_newyoga"
$pgTestName = "test_$pgName"
$previousDatabaseUrl = [Environment]::GetEnvironmentVariable('DJANGO_DATABASE_URL', 'Process')
$previousSettingsModule = [Environment]::GetEnvironmentVariable('DJANGO_SETTINGS_MODULE', 'Process')
$previousPythonPath = [Environment]::GetEnvironmentVariable('PYTHONPATH', 'Process')
$developmentDb = Join-Path $repo 'backend\db.sqlite3'
$developmentDbBefore = Get-FileFingerprint $developmentDb
$failure = $null
$cleanupErrors = [System.Collections.Generic.List[string]]::new()

try {
    New-Item -ItemType Directory -Path $taskRoot | Out-Null
    Invoke-Checked $bootstrap @('-m', 'venv', $venv)
    $python = Join-Path $venv 'Scripts\python.exe'
    Invoke-Checked $python @('-m', 'pip', 'install', '-r', $requirements)
    Invoke-Checked $python @('-m', 'pip', 'check')
    $actualPins = Read-ExactPins @(& $python -m pip freeze) 'pip freeze'
    if ($LASTEXITCODE -ne 0) { throw 'pip freeze failed' }
    $expected = @($expectedPins.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)==$($_.Value)" })
    $actual = @($actualPins.GetEnumerator() | Sort-Object Name | ForEach-Object { "$($_.Name)==$($_.Value)" })
    if (@(Compare-Object $expected $actual).Count -ne 0) { throw 'Installed packages differ from resolved lock' }

    if ($Database -eq 'sqlite') {
        $databaseUrl = 'sqlite:///' + ($sqlitePath -replace '\\', '/')
        $settingsPath = Join-Path $taskRoot 'task47_settings.py'
        $pythonSqlitePath = ($sqlitePath -replace '\\', '/').Replace("'", "\'")
        [IO.File]::WriteAllText(
            $settingsPath,
            "from pathlib import Path`nfrom config.settings import *`nBASE_DIR = Path('$($taskRoot -replace '\\', '/')')`nDATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': '$pythonSqlitePath'}}`n",
            [Text.UTF8Encoding]::new($false)
        )
        [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $null, 'Process')
        [Environment]::SetEnvironmentVariable('DJANGO_SETTINGS_MODULE', 'task47_settings', 'Process')
        [Environment]::SetEnvironmentVariable('PYTHONPATH', "$taskRoot;$repo\backend", 'Process')
        Write-Output "isolated_sqlite=$sqlitePath"
    } else {
        if ($pgName -notmatch '^ny47_[a-f0-9]{32}_newyoga$') { throw 'Unsafe PostgreSQL database name' }
        Invoke-Checked 'docker' @('compose', 'exec', '-T', 'postgres', 'createdb', '-U', 'newyoga', $pgName)
        $databaseUrl = "postgresql://newyoga:newyoga-local@127.0.0.1:54329/$pgName"
        [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $databaseUrl, 'Process')
        [Environment]::SetEnvironmentVariable('DJANGO_SETTINGS_MODULE', 'config.settings', 'Process')
        Write-Output "isolated_postgres=$pgName"
    }
    if ($FailAfterDatabaseCreate) { throw 'intentional_task47_suite_failure' }
    $manage = Join-Path $repo 'backend\manage.py'
    Invoke-Checked $python @($manage, 'migrate', '--noinput')
    Invoke-Checked $python @($manage, 'check')
    Invoke-Checked $python @($manage, 'makemigrations', '--check', '--dry-run')
    $schemaA = Join-Path $taskRoot 'schema-a.json'
    $schemaB = Join-Path $taskRoot 'schema-b.json'
    Invoke-Checked $python @($manage, 'spectacular', '--urlconf', 'config.v1_urls', '--validate', '--format', 'openapi-json', '--file', $schemaA)
    Invoke-Checked $python @($manage, 'spectacular', '--urlconf', 'config.v1_urls', '--validate', '--format', 'openapi-json', '--file', $schemaB)
    if ((Get-FileHash $schemaA -Algorithm SHA256).Hash -ne (Get-FileHash $schemaB -Algorithm SHA256).Hash) { throw 'OpenAPI generation is not deterministic' }
    if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($schemaA)) -cne [Convert]::ToBase64String([IO.File]::ReadAllBytes($schemaB))) { throw 'OpenAPI byte comparison failed' }
    if ([Convert]::ToBase64String([IO.File]::ReadAllBytes($schemaA)) -cne [Convert]::ToBase64String([IO.File]::ReadAllBytes((Join-Path $repo 'openapi\backend-v1.json')))) { throw 'OpenAPI artifact differs from generator' }
    Invoke-Checked $python @('-m', 'pytest', (Join-Path $repo 'backend\tests'), '-q', '--tb=short', '-p', 'no:cacheprovider')
    if ($Database -eq 'postgres') {
        Invoke-Checked $python @(
            '-m', 'pytest',
            (Join-Path $repo 'backend\tests\test_stage2_postgres_transactions.py'),
            (Join-Path $repo 'backend\tests\test_stage3_postgres_transactions.py'),
            (Join-Path $repo 'backend\tests\test_stage4_postgres_concurrency.py'),
            (Join-Path $repo 'backend\tests\test_stage5_postgres_concurrency.py'),
            '-q', '-p', 'no:cacheprovider'
        )
    }
    Write-Output "suite_database=$Database"
    Write-Output "bootstrap=$bootstrapVersion"
    Write-Output "locked_packages=$($expectedPins.Count)"
} catch {
    $failure = $_
} finally {
    [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $previousDatabaseUrl, 'Process')
    [Environment]::SetEnvironmentVariable('DJANGO_SETTINGS_MODULE', $previousSettingsModule, 'Process')
    [Environment]::SetEnvironmentVariable('PYTHONPATH', $previousPythonPath, 'Process')
    if ($Database -eq 'postgres') {
        foreach ($name in @($pgTestName, $pgName)) {
            try { Remove-PostgresDatabase $name } catch { $cleanupErrors.Add($_.Exception.Message) }
        }
    }
    try {
        $developmentDbAfter = Get-FileFingerprint $developmentDb
        if ($developmentDbAfter -cne $developmentDbBefore) { throw "Development SQLite changed: $developmentDbBefore -> $developmentDbAfter" }
    } catch { $cleanupErrors.Add($_.Exception.Message) }
    try {
        if (Test-Path -LiteralPath $taskRoot) { Remove-Item -LiteralPath $taskRoot -Recurse -Force }
        if (Test-Path -LiteralPath $taskRoot) { throw "Task root remains: $taskRoot" }
    } catch { $cleanupErrors.Add($_.Exception.Message) }
}

if ($cleanupErrors.Count -ne 0) { throw "Cleanup failed: $($cleanupErrors -join '; ')" }
Write-Output 'suite_cleanup=complete'
Write-Output "development_sqlite_unchanged=$developmentDbBefore"
if ($null -ne $failure) { throw $failure }
