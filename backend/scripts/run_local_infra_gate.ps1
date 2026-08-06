param(
    [string]$PostgresPassword = $env:YUYUE_POSTGRES_PASSWORD,
    [string]$PostgresBin = 'D:\postgresSQL\bin',
    [string]$RedisBin = 'D:\Redis for Windows',
    [string]$Python = 'D:\yuyue\backend\venv\Scripts\python.exe',
    [string]$ProjectRoot = 'D:\yuyue',
    [switch]$SkipObjectStorage,
    [switch]$SkipBackupRestore
)

$ErrorActionPreference = 'Stop'

if (-not (Test-Path -LiteralPath $Python)) {
    throw "Python venv not found at $Python. Create it with Python 3.12 first."
}
if ([string]::IsNullOrWhiteSpace($PostgresPassword)) {
    throw 'Set YUYUE_POSTGRES_PASSWORD or pass -PostgresPassword before running the local infra gate.'
}

$env:TEMP = Join-Path $ProjectRoot '.tmp'
$env:TMP = $env:TEMP
$env:PYTHONDONTWRITEBYTECODE = '1'
Remove-Item Env:PYTHONPATH -ErrorAction SilentlyContinue

New-Item -ItemType Directory -Path (Join-Path $env:TEMP 'redis') -Force | Out-Null

$redisCli = Join-Path $RedisBin 'redis-cli.exe'
$redisServer = Join-Path $RedisBin 'redis-server.exe'
if (-not (Test-Path -LiteralPath $redisCli)) {
    throw "redis-cli not found: $redisCli"
}

try {
    $pong = (& $redisCli ping 2>&1).ToString().Trim()
} catch {
    $pong = 'DOWN'
}
if ($pong -ne 'PONG') {
    if (-not (Test-Path -LiteralPath $redisServer)) {
        throw 'Redis is not running and redis-server.exe is missing.'
    }
    $redisConf = Join-Path $RedisBin 'redis.windows.conf'
    Start-Process -FilePath $redisServer `
        -ArgumentList $redisConf, '--dir', (Join-Path $env:TEMP 'redis'), '--logfile', (Join-Path $env:TEMP 'redis\redis.log') `
        -WindowStyle Hidden | Out-Null
    Start-Sleep -Seconds 2
    $pong = (& $redisCli ping 2>&1).ToString().Trim()
    if ($pong -ne 'PONG') {
        throw 'Unable to start local Redis on 127.0.0.1:6379.'
    }
}

$env:YUYUE_POSTGRES_PASSWORD = $PostgresPassword
Write-Host '== verify_local_infrastructure =='
& (Join-Path $ProjectRoot 'backend\scripts\verify_local_infrastructure.ps1') `
    -PostgresBin $PostgresBin `
    -RedisBin $RedisBin `
    -PostgresPassword $PostgresPassword

$ciDb = 'yuyuelian_local_gate'
$env:PGPASSWORD = $PostgresPassword
$psql = Join-Path $PostgresBin 'psql.exe'
$createdb = Join-Path $PostgresBin 'createdb.exe'
$rawDbExists = & $psql -h 127.0.0.1 -p 5432 -U postgres -d postgres -tAc `
    "SELECT 1 FROM pg_database WHERE datname='$ciDb';"
if ($LASTEXITCODE -ne 0) {
    throw "Unable to query database catalog for $ciDb."
}
$dbExists = if ($null -eq $rawDbExists) { '' } else { $rawDbExists.ToString().Trim() }
if ($dbExists -ne '1') {
    & $createdb -h 127.0.0.1 -p 5432 -U postgres $ciDb
    if ($LASTEXITCODE -ne 0) { throw "Unable to create database $ciDb" }
}

$env:DJANGO_SETTINGS_MODULE = 'config.settings.test'
$encodedPassword = [System.Uri]::EscapeDataString($PostgresPassword)
$env:DATABASE_URL = "postgresql://postgres:${encodedPassword}@127.0.0.1:5432/${ciDb}"
$env:REDIS_URL = 'redis://127.0.0.1:6379/1'
$env:REDIS_PROTOCOL = if ($RedisBin -like '*Redis for Windows*') { '2' } else { '3' }
$env:CI_INFRA_INTEGRATION = '1'
$env:DJANGO_SECRET_KEY = 'local-gate-django-secret-not-for-production-1234567890'
$env:JWT_SIGNING_KEY = 'local-gate-jwt-secret-independent-from-django-secret-987654321'
$env:DJANGO_ALLOWED_HOSTS = 'testserver,localhost,127.0.0.1'
$env:DJANGO_MEDIA_PUBLIC_BASE_URL = 'http://127.0.0.1:9000/yuyuelian-local'

if (-not $SkipObjectStorage) {
    $minioExe = 'D:\yuyue\.tools\minio\minio.exe'
    if (-not (Test-Path -LiteralPath $minioExe)) {
        Write-Warning 'MinIO binary not found at D:\yuyue\.tools\minio\minio.exe; skipping object storage integration.'
        $SkipObjectStorage = $true
    } else {
        $minioData = 'D:\yuyue\.tmp\minio-data'
        New-Item -ItemType Directory -Path $minioData -Force | Out-Null
        $minioProc = Get-Process minio -ErrorAction SilentlyContinue
        if (-not $minioProc) {
            $env:MINIO_ROOT_USER = 'yuyuelian-local-access'
            $env:MINIO_ROOT_PASSWORD = 'yuyuelian-local-secret-key'
            Start-Process -FilePath $minioExe `
                -ArgumentList 'server', $minioData, '--address', ':9000', '--console-address', ':9001' `
                -WindowStyle Hidden | Out-Null
            Start-Sleep -Seconds 3
        }
        $env:OBJECT_STORAGE_INTEGRATION = '1'
        $env:OBJECT_STORAGE_ENDPOINT_URL = 'http://127.0.0.1:9000'
        $env:OBJECT_STORAGE_ACCESS_KEY = 'yuyuelian-local-access'
        $env:OBJECT_STORAGE_SECRET_KEY = 'yuyuelian-local-secret-key'
        $env:OBJECT_STORAGE_BUCKET = 'yuyuelian-local'
        $env:OBJECT_STORAGE_REGION = 'us-east-1'
    }
}

Push-Location (Join-Path $ProjectRoot 'backend')
try {
    Write-Host '== migrate =='
    & $Python manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'migrate failed' }

    Write-Host '== pytest infrastructure gate =='
    $pytestArgs = @('core/tests/test_infrastructure.py', '-q')
    if ($SkipObjectStorage) {
        $pytestArgs += @('-k', 'not object_storage')
    }
    & $Python -m pytest @pytestArgs
    if ($LASTEXITCODE -ne 0) { throw 'infrastructure pytest failed' }

    if (-not $SkipBackupRestore) {
        Write-Host '== backup + isolated restore verify =='
        $backupRoot = 'D:\yuyue\backups\postgresql'
        $backup = & (Join-Path $ProjectRoot 'backend\scripts\backup_postgresql.ps1') `
            -Database $ciDb `
            -OutputRoot $backupRoot `
            -Password $PostgresPassword
        & (Join-Path $ProjectRoot 'backend\scripts\verify_postgresql_restore.ps1') `
            -BackupPath $backup.path `
            -Password $PostgresPassword
    }
}
finally {
    Pop-Location
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}

Write-Host 'LOCAL_INFRA_GATE_PASSED'
