param(
    [string]$PostgresBin = 'D:\postgresSQL\bin',
    [string]$HostName = '127.0.0.1',
    [int]$Port = 5432,
    [string]$Database = 'yuyue',
    [string]$User = 'postgres',
    [string]$Password = $env:YUYUE_POSTGRES_PASSWORD,
    [string]$OutputRoot = 'D:\yuyue\backups\postgresql'
)

$ErrorActionPreference = 'Stop'
$resolvedRoot = [System.IO.Path]::GetFullPath($OutputRoot)
if (-not $resolvedRoot.StartsWith('D:\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Backup output must be located on D:.'
}
if ([string]::IsNullOrWhiteSpace($Password)) {
    throw 'Provide -Password or YUYUE_POSTGRES_PASSWORD.'
}

$pgDump = Join-Path $PostgresBin 'pg_dump.exe'
$pgRestore = Join-Path $PostgresBin 'pg_restore.exe'
foreach ($executable in @($pgDump, $pgRestore)) {
    if (-not (Test-Path -LiteralPath $executable)) {
        throw "Required executable is missing: $executable"
    }
}

New-Item -ItemType Directory -Path $resolvedRoot -Force | Out-Null
$timestamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$backupPath = Join-Path $resolvedRoot "${Database}-${timestamp}.dump"
$manifestPath = "${backupPath}.manifest.json"
$previousPassword = $env:PGPASSWORD
try {
    $env:PGPASSWORD = $Password
    & $pgDump -h $HostName -p $Port -U $User -d $Database `
        --format=custom --compress=9 --no-owner --no-acl --file=$backupPath
    if ($LASTEXITCODE -ne 0) { throw 'pg_dump failed.' }
    & $pgRestore --list $backupPath | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'pg_restore could not read the backup.' }
}
finally {
    $env:PGPASSWORD = $previousPassword
}

$file = Get-Item -LiteralPath $backupPath
$manifest = [ordered]@{
    database = $Database
    created_at = (Get-Date).ToUniversalTime().ToString('o')
    path = $file.FullName
    size_bytes = $file.Length
    sha256 = (Get-FileHash -LiteralPath $backupPath -Algorithm SHA256).Hash
    format = 'postgresql-custom'
}
$manifest | ConvertTo-Json | Set-Content -LiteralPath $manifestPath -Encoding UTF8
$manifest
