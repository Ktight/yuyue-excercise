param(
    [string]$PythonExecutable,
    [string]$PostgresUser = 'newyoga',
    [string]$PostgresPassword = 'newyoga-local-only',
    [string]$PostgresDatabase = 'newyoga',
    [int]$PostgresPort = 54329,
    [int]$FrontendPort = 8080,
    [string]$ProjectName = 'newyoga-phase13-verification',
    [switch]$SkipBuild,
    [switch]$KeepRunning
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ($ProjectName -notmatch '^newyoga-phase13-[a-z0-9-]+$') {
    throw 'ProjectName must use the isolated newyoga-phase13-* namespace.'
}
$compose = @(
    'compose',
    '--project-name', $ProjectName,
    '--project-directory', $repositoryRoot,
    '-f', (Join-Path $repositoryRoot 'compose.yaml')
)
$started = $false
$failure = $null
$frontendOrigin = "http://127.0.0.1:$FrontendPort"
$composeEnvironment = [ordered]@{
    POSTGRES_DB = $PostgresDatabase
    POSTGRES_USER = $PostgresUser
    POSTGRES_PASSWORD = $PostgresPassword
    POSTGRES_PORT = [string]$PostgresPort
    FRONTEND_PORT = [string]$FrontendPort
    DJANGO_CSRF_TRUSTED_ORIGINS = "$frontendOrigin,http://localhost:$FrontendPort"
    DJANGO_CORS_ALLOWED_ORIGINS = "$frontendOrigin,http://localhost:$FrontendPort"
}
$previousComposeEnvironment = @{}

foreach ($entry in $composeEnvironment.GetEnumerator()) {
    $previousComposeEnvironment[$entry.Key] = [Environment]::GetEnvironmentVariable($entry.Key, 'Process')
    Set-Item -LiteralPath "Env:$($entry.Key)" -Value $entry.Value
}

function Restore-ComposeEnvironment {
    foreach ($entry in $previousComposeEnvironment.GetEnumerator()) {
        if ($null -eq $entry.Value) {
            Remove-Item -LiteralPath "Env:$($entry.Key)" -ErrorAction SilentlyContinue
        } else {
            Set-Item -LiteralPath "Env:$($entry.Key)" -Value $entry.Value
        }
    }
}

function Invoke-Docker {
    param([Parameter(Mandatory = $true)][string[]]$Arguments)
    & docker @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Docker command failed ($LASTEXITCODE): docker $($Arguments -join ' ')"
    }
}

try {
    Invoke-Docker @('info', '--format', '{{.ServerVersion}}')
    Invoke-Docker ($compose + @('config', '--quiet'))
    $up = $compose + @('up', '--detach', '--wait')
    if (-not $SkipBuild) { $up += '--build' }
    # Mark ownership before `up --wait`: an unhealthy dependency makes Docker
    # return non-zero after resources have already been created.
    $started = $true
    Invoke-Docker $up

    $frontend = "$frontendOrigin/"
    $api = "${frontend}api/"
    $frontendResponse = Invoke-WebRequest -UseBasicParsing -Uri $frontend -TimeoutSec 10
    $apiResponse = Invoke-WebRequest -UseBasicParsing -Uri $api -TimeoutSec 10
    if ($frontendResponse.StatusCode -ne 200 -or $apiResponse.StatusCode -ne 200) {
        throw 'Frontend or proxied API smoke request did not return HTTP 200.'
    }

    $samples = @()
    1..20 | ForEach-Object {
        $watch = [Diagnostics.Stopwatch]::StartNew()
        $response = Invoke-WebRequest -UseBasicParsing -Uri $api -TimeoutSec 10
        $watch.Stop()
        if ($response.StatusCode -ne 200) { throw "API benchmark request failed: $($response.StatusCode)" }
        $samples += $watch.Elapsed.TotalMilliseconds
    }
    $sorted = @($samples | Sort-Object)
    $p95 = $sorted[[Math]::Ceiling($sorted.Count * 0.95) - 1]
    if ($p95 -ge 200) { throw "Proxied API p95 is $([Math]::Round($p95, 2))ms, budget is <200ms." }

    $databaseUrl = "postgresql://${PostgresUser}:${PostgresPassword}@127.0.0.1:${PostgresPort}/${PostgresDatabase}"
    $coreArguments = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $repositoryRoot 'scripts\verify_phase13_core.ps1'), '-DatabaseUrl', $databaseUrl)
    if ($PythonExecutable) { $coreArguments += @('-PythonExecutable', $PythonExecutable) }
    & powershell.exe @coreArguments
    if ($LASTEXITCODE -ne 0) { throw 'Phase 13 PostgreSQL core suite failed.' }

    Write-Output 'phase13_docker=passed'
    Write-Output "frontend=$frontend"
    Write-Output "api_p95_ms=$([Math]::Round($p95, 2))"
} catch {
    $failure = $_
    if ($started) {
        & docker @($compose + @('logs', '--no-color', '--tail', '200'))
    }
} finally {
    if ($started -and -not $KeepRunning) {
        # This verifier owns its isolated project namespace. Removing those
        # dedicated volumes makes database credentials and migrations
        # reproducible without touching any developer preview data.
        & docker @($compose + @('down', '--volumes', '--remove-orphans'))
        if ($LASTEXITCODE -ne 0 -and $null -eq $failure) {
            $failure = [InvalidOperationException]::new('docker compose down failed.')
        }
    }
    Restore-ComposeEnvironment
}

if ($null -ne $failure) { throw $failure }
