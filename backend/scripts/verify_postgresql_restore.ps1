param(
    [Parameter(Mandatory = $true)]
    [string]$BackupPath,
    [string]$PostgresBin = 'D:\postgresSQL\bin',
    [string]$HostName = '127.0.0.1',
    [int]$Port = 5432,
    [string]$User = 'postgres',
    [string]$Password = $env:YUYUE_POSTGRES_PASSWORD
)

$ErrorActionPreference = 'Stop'
$resolvedBackup = [System.IO.Path]::GetFullPath($BackupPath)
if (-not $resolvedBackup.StartsWith('D:\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Restore verification only accepts backups located on D:.'
}
if (-not (Test-Path -LiteralPath $resolvedBackup -PathType Leaf)) {
    throw "Backup does not exist: $resolvedBackup"
}
if ([string]::IsNullOrWhiteSpace($Password)) {
    throw 'Provide -Password or YUYUE_POSTGRES_PASSWORD.'
}

$createdb = Join-Path $PostgresBin 'createdb.exe'
$dropdb = Join-Path $PostgresBin 'dropdb.exe'
$pgRestore = Join-Path $PostgresBin 'pg_restore.exe'
$psql = Join-Path $PostgresBin 'psql.exe'
foreach ($executable in @($createdb, $dropdb, $pgRestore, $psql)) {
    if (-not (Test-Path -LiteralPath $executable)) {
        throw "Required executable is missing: $executable"
    }
}

$scratchDatabase = 'yuyue_restore_verify_' + (Get-Date -Format 'yyyyMMddHHmmss')
$previousPassword = $env:PGPASSWORD
$created = $false
try {
    $env:PGPASSWORD = $Password
    & $createdb -h $HostName -p $Port -U $User $scratchDatabase
    if ($LASTEXITCODE -ne 0) { throw 'Unable to create restore verification database.' }
    $created = $true

    & $pgRestore -h $HostName -p $Port -U $User -d $scratchDatabase `
        --no-owner --no-acl --exit-on-error $resolvedBackup
    if ($LASTEXITCODE -ne 0) { throw 'Restore verification failed.' }

    $migrationCount = & $psql -h $HostName -p $Port -U $User `
        -d $scratchDatabase -v ON_ERROR_STOP=1 -tAc `
        'SELECT count(*) FROM django_migrations;'
    if ($LASTEXITCODE -ne 0 -or [int]$migrationCount -lt 1) {
        throw 'Restored database does not contain Django migration history.'
    }

    [pscustomobject]@{
        Backup = $resolvedBackup
        ScratchDatabase = $scratchDatabase
        MigrationRows = [int]$migrationCount
        VerifiedAt = (Get-Date).ToUniversalTime().ToString('o')
        RestoreVerified = $true
    }
}
finally {
    if ($created -and $scratchDatabase.StartsWith('yuyue_restore_verify_')) {
        & $dropdb -h $HostName -p $Port -U $User --if-exists $scratchDatabase
    }
    $env:PGPASSWORD = $previousPassword
}
