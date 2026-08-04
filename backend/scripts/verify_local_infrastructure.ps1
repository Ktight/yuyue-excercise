param(
    [string]$PostgresBin = 'D:\postgresSQL\bin',
    [string]$RedisBin = 'D:\Redis for Windows',
    [string]$PostgresHost = '127.0.0.1',
    [int]$PostgresPort = 5432,
    [string]$PostgresDatabase = 'postgres',
    [string]$PostgresUser = 'postgres',
    [string]$PostgresPassword = $env:YUYUE_POSTGRES_PASSWORD,
    [string]$RedisHost = '127.0.0.1',
    [int]$RedisPort = 6379,
    [string]$RedisPassword = $env:YUYUE_REDIS_PASSWORD
)

$ErrorActionPreference = 'Stop'

$pgReady = Join-Path $PostgresBin 'pg_isready.exe'
$pgConfig = Join-Path $PostgresBin 'pg_config.exe'
$psql = Join-Path $PostgresBin 'psql.exe'
$redisCli = Join-Path $RedisBin 'redis-cli.exe'

foreach ($executable in @($pgReady, $pgConfig, $psql, $redisCli)) {
    if (-not (Test-Path -LiteralPath $executable)) {
        throw "Required executable is missing: $executable"
    }
}

& $pgReady -h $PostgresHost -p $PostgresPort
if ($LASTEXITCODE -ne 0) {
    throw 'PostgreSQL is not listening or is not ready.'
}
$postgresBinaryVersion = (& $pgConfig --version).Trim()

if ([string]::IsNullOrWhiteSpace($PostgresPassword)) {
    throw 'Provide -PostgresPassword or YUYUE_POSTGRES_PASSWORD for authenticated SQL verification.'
}
$previousPgPassword = $env:PGPASSWORD
try {
    $env:PGPASSWORD = $PostgresPassword
    $postgresServerVersionOutput = & $psql `
        -h $PostgresHost `
        -p $PostgresPort `
        -U $PostgresUser `
        -d $PostgresDatabase `
        -v ON_ERROR_STOP=1 `
        -tAc 'SHOW server_version;'
    if ($LASTEXITCODE -ne 0) {
        throw 'PostgreSQL authentication or SQL verification failed.'
    }
    $postgresServerVersion = (
        $postgresServerVersionOutput | Out-String
    ).Trim()
    if ([string]::IsNullOrWhiteSpace($postgresServerVersion)) {
        throw 'PostgreSQL returned an empty server version.'
    }
}
finally {
    $env:PGPASSWORD = $previousPgPassword
}

$redisArgs = @('-h', $RedisHost, '-p', $RedisPort)
if (-not [string]::IsNullOrWhiteSpace($RedisPassword)) {
    $redisArgs += @('--no-auth-warning', '-a', $RedisPassword)
}
$redisPong = (& $redisCli @redisArgs ping).Trim()
if ($LASTEXITCODE -ne 0 -or $redisPong -ne 'PONG') {
    throw 'Redis PING verification failed.'
}
$redisVersionLine = & $redisCli @redisArgs INFO server |
    Select-String '^redis_version:' |
    Select-Object -First 1
if ($null -eq $redisVersionLine) {
    throw 'Unable to read the Redis server version.'
}

[pscustomobject]@{
    PostgreSQLBinary = $postgresBinaryVersion
    PostgreSQLServer = $postgresServerVersion
    PostgreSQLReady = $true
    RedisServer = $redisVersionLine.Line.Split(':', 2)[1].Trim()
    RedisReady = $true
}
