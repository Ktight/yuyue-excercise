param(
    [Parameter(Mandatory = $true)][string]$BootstrapPython,
    [ValidateSet('sqlite', 'postgres', 'all')][string]$Database = 'all',
    [ValidateRange(5, 7200)][int]$TotalTimeoutSeconds = 3600,
    [ValidateRange(2, 3600)][int]$StageTimeoutSeconds = 1200,
    [ValidateRange(2, 120)][int]$CleanupTimeoutSeconds = 30,
    [int]$TestChildSleepSeconds = 0,
    [int]$TestCleanupSleepSeconds = 0,
    [switch]$SkipReleaseStages
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
# Some managed launchers expose both Path and PATH. Windows PowerShell 5's
# Start-Process rejects that inherited dictionary, so canonicalize it inside
# this short-lived verifier process before any child is created.
$canonicalProcessPath = [Environment]::GetEnvironmentVariable('PATH', 'Process')
[Environment]::SetEnvironmentVariable('Path', $null, 'Process')
[Environment]::SetEnvironmentVariable('PATH', $canonicalProcessPath, 'Process')
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$taskId = [guid]::NewGuid().ToString('N')
$taskRoot = Join-Path $env:TEMP "newyoga-stage7-$taskId"
$objectRecordId = [Convert]::ToInt64($taskId.Substring(0, 12), 16)
$objectPrefix = "training-records/$objectRecordId/"
$deadline = [DateTime]::UtcNow.AddSeconds($TotalTimeoutSeconds)
$children = [System.Collections.Generic.List[int]]::new()
$ownedDatabases = [System.Collections.Generic.HashSet[string]]::new()
$mediaCleanupRequired = $false
$previous = @{}
$cleanupErrors = [System.Collections.Generic.List[string]]::new()

Add-Type -TypeDefinition @'
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class Stage7ProcessTree {
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Auto)]
    struct PROCESSENTRY32 {
        public uint dwSize; public uint cntUsage; public uint th32ProcessID;
        public IntPtr th32DefaultHeapID; public uint th32ModuleID; public uint cntThreads;
        public uint th32ParentProcessID; public int pcPriClassBase; public uint dwFlags;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst=260)] public string szExeFile;
    }
    [DllImport("kernel32.dll", SetLastError=true)] static extern IntPtr CreateToolhelp32Snapshot(uint flags, uint processId);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool Process32First(IntPtr snapshot, ref PROCESSENTRY32 entry);
    [DllImport("kernel32.dll", SetLastError=true)] static extern bool Process32Next(IntPtr snapshot, ref PROCESSENTRY32 entry);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr handle);
    public static int[] Tree(int root) {
        var parents=new Dictionary<int,int>(); IntPtr snapshot=CreateToolhelp32Snapshot(2,0);
        if(snapshot==new IntPtr(-1)) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        try { var entry=new PROCESSENTRY32(); entry.dwSize=(uint)Marshal.SizeOf(entry);
            if(Process32First(snapshot,ref entry)) do { parents[(int)entry.th32ProcessID]=(int)entry.th32ParentProcessID; } while(Process32Next(snapshot,ref entry));
        } finally { CloseHandle(snapshot); }
        var result=new List<int>(); result.Add(root); bool changed=true;
        while(changed){ changed=false; foreach(var pair in parents) if(!result.Contains(pair.Key) && result.Contains(pair.Value)){result.Add(pair.Key); changed=true;} }
        return result.ToArray();
    }
}
'@

function Get-RemainingSeconds {
    $remaining = [int][Math]::Floor(($deadline - [DateTime]::UtcNow).TotalSeconds)
    if ($remaining -le 0) { throw 'stage7_total_deadline_exceeded' }
    return [Math]::Min($remaining, $StageTimeoutSeconds)
}

function Stop-OwnedProcessTree([int]$RootPid) {
    if(-not (Get-Process -Id $RootPid -ErrorAction SilentlyContinue)){return}
    $ownedIds=@([Stage7ProcessTree]::Tree($RootPid))
    Write-Host "owned_process_tree=$($ownedIds -join ',')"
    $killer=Start-Process -FilePath "$env:SystemRoot\System32\taskkill.exe" -ArgumentList @('/PID',[string]$RootPid,'/T','/F') -WindowStyle Hidden -PassThru
    if(-not $killer.WaitForExit(10000)){
        Stop-Process -Id $killer.Id -Force -ErrorAction SilentlyContinue
        $killer.WaitForExit(2000) | Out-Null
        throw "Process-tree cleanup timed out: $RootPid"
    }
    foreach($ownedId in @($ownedIds | Sort-Object -Descending)){Stop-Process -Id $ownedId -Force -ErrorAction SilentlyContinue}
    $stopDeadline=[DateTime]::UtcNow.AddSeconds([Math]::Min(10,$CleanupTimeoutSeconds))
    do {
        $visible=@($ownedIds | Where-Object {Get-Process -Id $_ -ErrorAction SilentlyContinue})
        if(-not $visible.Count){return}
        [Threading.ManualResetEventSlim]::new($false).Wait(50)
    } while([DateTime]::UtcNow -lt $stopDeadline)
    throw "Owned processes remain after bounded Stop/Wait: $($visible -join ',')"
}

function Invoke-Bounded([string]$Name, [string]$Executable, [string[]]$Arguments) {
    $stdout = Join-Path $taskRoot "$Name.stdout.log"; $stderr = Join-Path $taskRoot "$Name.stderr.log"
    $exitFile = Join-Path $taskRoot "$Name.exit"
    $payload = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes((@{ executable=$Executable; arguments=$Arguments } | ConvertTo-Json -Compress)))
    $wrapper = "`$p=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('$payload'))|ConvertFrom-Json;& `$p.executable @(`$p.arguments);`$c=`$LASTEXITCODE;if(`$null -eq `$c){`$c=0};[IO.File]::WriteAllText('$($exitFile.Replace("'", "''"))',[string]`$c);exit `$c"
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
    $process = Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-EncodedCommand',$encoded) -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    $children.Add($process.Id); Write-Output "stage=$Name pid=$($process.Id)"
    $limit = Get-RemainingSeconds
    $completed = $process.WaitForExit($limit * 1000)
    if (-not $completed) {
        Stop-OwnedProcessTree $process.Id
        Register-DatabasesFromLog $stdout
        throw "stage_timeout:${Name}:${limit}s"
    }
    $process.Refresh()
    if (Test-Path $stdout) { Get-Content $stdout }
    Register-DatabasesFromLog $stdout
    if (Test-Path $stderr) { Get-Content $stderr | Write-Error -ErrorAction Continue }
    if (-not (Test-Path -LiteralPath $exitFile)) { throw "stage_exit_missing:$Name" }
    $exitCode = (Get-Content -Raw -LiteralPath $exitFile).Trim()
    if ($exitCode -ne '0') { throw "stage_failed:${Name}:$exitCode" }
}

function Invoke-CleanupBounded([string]$Name, [string]$Executable, [string[]]$Arguments) {
    $stdout = Join-Path $taskRoot "cleanup-$Name.stdout.log"; $stderr = Join-Path $taskRoot "cleanup-$Name.stderr.log"
    $exitFile = Join-Path $taskRoot "cleanup-$Name.exit"
    $payload = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes((@{ executable=$Executable; arguments=$Arguments } | ConvertTo-Json -Compress)))
    $wrapper = "`$p=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('$payload'))|ConvertFrom-Json;& `$p.executable @(`$p.arguments);`$c=`$LASTEXITCODE;if(`$null -eq `$c){`$c=0};[IO.File]::WriteAllText('$($exitFile.Replace("'", "''"))',[string]`$c);exit `$c"
    $encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($wrapper))
    $process = Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-EncodedCommand',$encoded) -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru
    Write-Host "cleanup_stage=$Name pid=$($process.Id)"
    Wait-Process -Id $process.Id -Timeout $CleanupTimeoutSeconds -ErrorAction SilentlyContinue
    if (Get-Process -Id $process.Id -ErrorAction SilentlyContinue) {
        Stop-OwnedProcessTree $process.Id
        throw "cleanup_timeout:${Name}:${CleanupTimeoutSeconds}s"
    }
    if (-not (Test-Path $exitFile)) { throw "cleanup_exit_missing:$Name" }
    $exitCode=(Get-Content -Raw $exitFile).Trim()
    if ($exitCode -ne '0') { throw "cleanup_failed:${Name}:$exitCode" }
    if (Test-Path $stdout) { $content=Get-Content -Raw $stdout; if($null -ne $content){return $content.Trim()} }
    return ''
}

function Register-DatabasesFromLog([string]$Path) {
    if (-not (Test-Path -LiteralPath $Path)) { return }
    foreach ($line in Get-Content -LiteralPath $Path) {
        if ($line -match '^isolated_postgres=(ny47_[a-f0-9]{32}_newyoga|newyoga_task47_runtime_[a-f0-9]{32})$') {
            [void]$ownedDatabases.Add($Matches[1]); [void]$ownedDatabases.Add("test_$($Matches[1])")
        }
    }
}

function Remove-StageDatabases {
    foreach ($name in @($ownedDatabases)) {
        try {
            if ($name -notmatch '^(test_)?(ny47_[a-f0-9]{32}_newyoga|newyoga_task47_runtime_[a-f0-9]{32}|ny54_[a-f0-9]{32})$') { throw "Unsafe owned database: $name" }
            [void](Invoke-CleanupBounded "terminate-$name" 'docker' @('compose','exec','-T','postgres','psql','-U','newyoga','-d','postgres','-v','ON_ERROR_STOP=1','-c',"SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$name' AND pid <> pg_backend_pid();"))
            [void](Invoke-CleanupBounded "drop-$name" 'docker' @('compose','exec','-T','postgres','dropdb','-U','newyoga','--if-exists',$name))
            $count=Invoke-CleanupBounded "verify-$name" 'docker' @('compose','exec','-T','postgres','psql','-U','newyoga','-d','postgres','-tA','-v','ON_ERROR_STOP=1','-c',"SELECT count(*) FROM pg_database WHERE datname = '$name';")
            if($count -ne '0'){throw "Owned database remains: $name"}
        } catch { $cleanupErrors.Add($_.Exception.Message) }
    }
}

$environment = @{
    RUN_MINIO_INTEGRATION='0'; STAGE7_OBJECT_RECORD_ID="$objectRecordId"; STAGE7_OBJECT_PREFIX=$objectPrefix
    MEDIA_S3_ENDPOINT_URL='http://127.0.0.1:59000'; MEDIA_S3_PUBLIC_ENDPOINT_URL='http://127.0.0.1:59000'
    MEDIA_S3_REGION='us-east-1'; MEDIA_S3_ACCESS_KEY_ID='newyoga-minio'; MEDIA_S3_SECRET_ACCESS_KEY='newyoga-minio-local-secret'
    MEDIA_S3_BUCKET='newyoga-media'; DJANGO_SETTINGS_MODULE='config.settings'; PYTHONPATH=(Join-Path $repo 'backend')
    DJANGO_DATABASE_URL=$null
}

try {
    New-Item -ItemType Directory -Path $taskRoot | Out-Null
    foreach ($name in $environment.Keys) { $previous[$name]=[Environment]::GetEnvironmentVariable($name,'Process'); [Environment]::SetEnvironmentVariable($name,$environment[$name],'Process') }
    Write-Output "stage7_temp=$taskRoot"; Write-Output "stage7_object_prefix=$objectPrefix"
    if ($TestChildSleepSeconds -gt 0) {
        Write-Output "stage7_descendant_token=$taskId"
        Invoke-Bounded 'deadline-probe' 'powershell.exe' @('-NoProfile','-Command',"`$env:STAGE7_DESCENDANT_TOKEN='$taskId'; Start-Sleep -Seconds $TestChildSleepSeconds")
    }
    if ($TestChildSleepSeconds -le 0) {
    Invoke-Bounded 'venv' $BootstrapPython @('-m','venv',(Join-Path $taskRoot 'venv'))
    $python=Join-Path $taskRoot 'venv\Scripts\python.exe'
    Invoke-Bounded 'install' $python @('-m','pip','install','-r',(Join-Path $repo 'requirements\resolved.txt'))
    Invoke-Bounded 'pip-check' $python @('-m','pip','check')
    if (-not $SkipReleaseStages) {
        $databases=if($Database -eq 'all'){@('sqlite','postgres')}else{@($Database)}
        foreach($databaseName in $databases) {
            Invoke-Bounded "suite-$databaseName" 'powershell.exe' @('-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'verify_backend_v1_suite.ps1'),'-BootstrapPython',$BootstrapPython,'-Database',$databaseName)
            Invoke-Bounded "runtime-$databaseName" 'powershell.exe' @('-ExecutionPolicy','Bypass','-File',(Join-Path $PSScriptRoot 'verify_backend_v1_runtime.ps1'),'-BootstrapPython',$BootstrapPython,'-Database',$databaseName)
        }
    }
    [Environment]::SetEnvironmentVariable('RUN_MINIO_INTEGRATION','1','Process')
    $mediaDatabase="ny54_$taskId"; [void]$ownedDatabases.Add($mediaDatabase); [void]$ownedDatabases.Add("test_$mediaDatabase")
    Invoke-Bounded 'media-pg-create' 'docker' @('compose','exec','-T','postgres','createdb','-U','newyoga',$mediaDatabase)
    [Environment]::SetEnvironmentVariable('DJANGO_DATABASE_URL',"postgresql://newyoga:newyoga-local@127.0.0.1:54329/$mediaDatabase",'Process')
    Invoke-Bounded 'media-pg-migrate' $python @((Join-Path $repo 'backend\manage.py'),'migrate','--noinput')
    Invoke-Bounded 'media-check' $python @((Join-Path $repo 'backend\manage.py'),'check')
    Invoke-Bounded 'media-migration-drift' $python @((Join-Path $repo 'backend\manage.py'),'makemigrations','--check','--dry-run')
    Invoke-Bounded 'media-pg-identity' $python @('-c',"import django; django.setup(); from django.db import connection; print('stage7_media_database_vendor='+connection.vendor); print('stage7_media_database_name='+connection.settings_dict['NAME'])")
    $mediaCleanupRequired = $true
    foreach($round in 1..2) {
        Invoke-Bounded "minio-$round" $python @('-m','pytest',(Join-Path $repo 'backend\tests\test_stage7_media_minio.py'),'-q','-p','no:cacheprovider')
    }
    }
} finally {
    foreach($childProcessId in @($children)) { if(Get-Process -Id $childProcessId -ErrorAction SilentlyContinue){ try{Stop-OwnedProcessTree $childProcessId}catch{$cleanupErrors.Add($_.Exception.Message)} } }
    if($TestCleanupSleepSeconds -gt 0) {
        try { [void](Invoke-CleanupBounded 'deadline-probe' 'powershell.exe' @('-NoProfile','-Command',"Start-Sleep -Seconds $TestCleanupSleepSeconds")) }
        catch { $cleanupErrors.Add($_.Exception.Message) }
    }
    Remove-StageDatabases
    if ($mediaCleanupRequired) {
        try {
            [void](Invoke-CleanupBounded 'minio-prefix' 'docker' @('run','--rm','--network','newyoga_default','--entrypoint','/bin/sh','quay.io/minio/mc:RELEASE.2025-04-16T18-13-26Z','-c',"mc alias set local http://minio:9000 newyoga-minio newyoga-minio-local-secret >/dev/null && mc rm --recursive --force local/newyoga-media/$objectPrefix >/dev/null 2>&1 || true; mc find local/newyoga-media --path '$objectPrefix' > /tmp/stage7-prefix; test ! -s /tmp/stage7-prefix"))
        } catch { $cleanupErrors.Add($_.Exception.Message) }
    }
    foreach($name in $environment.Keys){[Environment]::SetEnvironmentVariable($name,$previous[$name],'Process')}
    foreach($name in $environment.Keys){
        if([Environment]::GetEnvironmentVariable($name,'Process') -ne $previous[$name]){$cleanupErrors.Add("Environment was not restored: $name")}
    }
    try { if(Test-Path $taskRoot){Remove-Item $taskRoot -Recurse -Force}; if(Test-Path $taskRoot){throw "TEMP remains: $taskRoot"} } catch {$cleanupErrors.Add($_.Exception.Message)}
}
if($cleanupErrors.Count){throw "stage7_cleanup_failed:$($cleanupErrors -join '; ')"}
Write-Output 'stage7_cleanup=complete'
