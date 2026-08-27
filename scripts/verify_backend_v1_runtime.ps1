param(
    [Parameter(Mandatory = $true)][string]$BootstrapPython,
    [Parameter(Mandatory = $true)][ValidateSet('sqlite', 'postgres')][string]$Database,
    [ValidateRange(5, 120)][int]$StartupTimeoutSeconds = 20,
    [ValidateRange(1, 30)][int]$RequestTimeoutSeconds = 5,
    [string]$RequirementsPath,
    [switch]$FailAfterStart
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
    if ($Name -notmatch '^(test_)?newyoga_task47_runtime_[a-f0-9]{32}$') { throw "Unsafe PostgreSQL database name: $Name" }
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
$taskRoot = Join-Path $env:TEMP ("newyoga-task47-runtime-" + [guid]::NewGuid().ToString('N'))
$venv = Join-Path $taskRoot 'venv'
$sqlitePath = Join-Path $taskRoot 'runtime.sqlite3'
$stdoutPath = Join-Path $taskRoot 'runserver.stdout.log'
$stderrPath = Join-Path $taskRoot 'runserver.stderr.log'
$pgName = "newyoga_task47_runtime_$([guid]::NewGuid().ToString('N'))"
$previousDatabaseUrl = [Environment]::GetEnvironmentVariable('DJANGO_DATABASE_URL', 'Process')
$previousPythonPath = [Environment]::GetEnvironmentVariable('PYTHONPATH', 'Process')
$settingsEnvironment = [Environment]::GetEnvironmentVariables('Process')
$previousSettingsModuleExisted = $settingsEnvironment.Contains('DJANGO_SETTINGS_MODULE')
$previousSettingsModule = [Environment]::GetEnvironmentVariable('DJANGO_SETTINGS_MODULE', 'Process')
$developmentDb = Join-Path $repo 'backend\db.sqlite3'
$developmentDbBefore = Get-FileFingerprint $developmentDb
$server = $null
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
        Write-Output "isolated_sqlite=$sqlitePath"
    } else {
        if ($pgName -notmatch '^newyoga_task47_runtime_[a-f0-9]{32}$') { throw 'Unsafe PostgreSQL database name' }
        Invoke-Checked 'docker' @('compose', 'exec', '-T', 'postgres', 'createdb', '-U', 'newyoga', $pgName)
        $databaseUrl = "postgresql://newyoga:newyoga-local@127.0.0.1:54329/$pgName"
        Write-Output "isolated_postgres=$pgName"
    }
    [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $databaseUrl, 'Process')
    [Environment]::SetEnvironmentVariable('PYTHONPATH', (Join-Path $repo 'backend'), 'Process')
    [Environment]::SetEnvironmentVariable('DJANGO_SETTINGS_MODULE', 'config.settings', 'Process')
    $manage = Join-Path $repo 'backend\manage.py'
    Invoke-Checked $python @($manage, 'migrate', '--noinput')
    Invoke-Checked $python @('-c', 'from config.wsgi import application; print(type(application).__name__)')

    $listener = [Net.Sockets.TcpListener]::new([Net.IPAddress]::Loopback, 0)
    $listener.Start()
    $port = ([Net.IPEndPoint]$listener.LocalEndpoint).Port
    $listener.Stop()
    $server = Start-Process -FilePath $python -ArgumentList @($manage, 'runserver', "127.0.0.1:$port", '--noreload') -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput $stdoutPath -RedirectStandardError $stderrPath -PassThru
    Write-Output "runserver_pid=$($server.Id)"
    Write-Output "runserver_port=$port"
    if ($FailAfterStart) { throw 'intentional_task47_runtime_failure' }

    Add-Type -AssemblyName System.Net.Http
    $http = [System.Net.Http.HttpClient]::new()
    $http.Timeout = [TimeSpan]::FromSeconds($RequestTimeoutSeconds)
    $watch = [Diagnostics.Stopwatch]::StartNew()
    $response = $null
    while ($watch.Elapsed.TotalSeconds -lt $StartupTimeoutSeconds) {
        if ($server.HasExited) { throw "runserver exited early with code $($server.ExitCode)" }
        try {
            $candidate = $http.GetAsync("http://127.0.0.1:$port/api/v1/auth/session").GetAwaiter().GetResult()
            if ($null -ne $candidate) { $response = $candidate; break }
        } catch {
            Start-Sleep -Milliseconds 100
        }
    }
    if ($null -eq $response) { throw "runserver did not answer within $StartupTimeoutSeconds seconds" }
    $body = $response.Content.ReadAsStringAsync().GetAwaiter().GetResult() | ConvertFrom-Json
    if ([int]$response.StatusCode -ne 401) { throw "Expected HTTP 401, got $([int]$response.StatusCode)" }
    if ($body.error.code -ne 'authentication_required') { throw "Unexpected error code: $($body.error.code)" }
    if (@($body.error.details.PSObject.Properties).Count -ne 0) { throw 'Expected empty error.details object' }
    $requestIds = @($response.Headers.GetValues('X-Request-ID'))
    if ($requestIds.Count -ne 1 -or $requestIds[0] -ne $body.error.request_id) { throw 'X-Request-ID mismatch' }
    $authHeaders = @($response.Headers.WwwAuthenticate | ForEach-Object { $_.Scheme })
    if ($authHeaders -notcontains 'Session') { throw 'WWW-Authenticate Session missing' }
    $setCookies = @($response.Headers.GetValues('Set-Cookie'))
    if (-not ($setCookies | Where-Object { $_ -match '(^|;\s*)csrftoken=' })) { throw 'csrftoken cookie missing' }
    Write-Output 'http_status=401'
    Write-Output 'http_error=authentication_required'
    Write-Output "startup_elapsed_ms=$($watch.ElapsedMilliseconds)"
    Write-Output "locked_packages=$($expectedPins.Count)"
} catch {
    $failure = $_
} finally {
    [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL', $previousDatabaseUrl, 'Process')
    [Environment]::SetEnvironmentVariable('PYTHONPATH', $previousPythonPath, 'Process')
    if ($previousSettingsModuleExisted) {
        [Environment]::SetEnvironmentVariable('DJANGO_SETTINGS_MODULE', $previousSettingsModule, 'Process')
    } else {
        [Environment]::SetEnvironmentVariable('DJANGO_SETTINGS_MODULE', $null, 'Process')
    }
    if ($null -ne $server) {
        try {
            if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force }
            Wait-Process -Id $server.Id -Timeout 5 -ErrorAction SilentlyContinue
            if (Get-Process -Id $server.Id -ErrorAction SilentlyContinue) { throw "Process remains: $($server.Id)" }
            Write-Output "runserver_pid_cleaned=$($server.Id)"
        } catch { $cleanupErrors.Add($_.Exception.Message) }
    }
    if ($Database -eq 'postgres') {
        foreach ($name in @("test_$pgName", $pgName)) {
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
Write-Output 'runtime_cleanup=complete'
Write-Output "development_sqlite_unchanged=$developmentDbBefore"
if ($null -ne $failure) { throw $failure }
