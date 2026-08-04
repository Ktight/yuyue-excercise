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
        throw "缺少可执行文件：$executable"
    }
}

& $pgReady -h $PostgresHost -p $PostgresPort
if ($LASTEXITCODE -ne 0) {
    throw 'PostgreSQL 未监听或尚未就绪。'
}
$postgresBinaryVersion = (& $pgConfig --version).Trim()

if ([string]::IsNullOrWhiteSpace($PostgresPassword)) {
    throw '请通过 -PostgresPassword 或 YUYUE_POSTGRES_PASSWORD 提供数据库密码，以完成真实 SQL 验证。'
}
$previousPgPassword = $env:PGPASSWORD
try {
    $env:PGPASSWORD = $PostgresPassword
    $postgresServerVersion = (
        & $psql -h $PostgresHost -p $PostgresPort -U $PostgresUser `
            -d $PostgresDatabase -v ON_ERROR_STOP=1 -tAc 'SHOW server_version;'
    ).Trim()
    if ($LASTEXITCODE -ne 0) {
        throw 'PostgreSQL 身份认证或 SQL 查询失败。'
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
    throw 'Redis PING 验证失败。'
}
$redisVersionLine = & $redisCli @redisArgs INFO server |
    Select-String '^redis_version:' |
    Select-Object -First 1
if ($null -eq $redisVersionLine) {
    throw '无法读取 Redis 版本。'
}

[pscustomobject]@{
    PostgreSQLBinary = $postgresBinaryVersion
    PostgreSQLServer = $postgresServerVersion
    PostgreSQLReady = $true
    RedisServer = $redisVersionLine.Line.Split(':', 2)[1].Trim()
    RedisReady = $true
}
