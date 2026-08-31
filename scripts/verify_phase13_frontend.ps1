param(
    [string]$AndroidSdk,
    [string]$JavaHome,
    [switch]$Offline
)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$repositoryRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$frontendRoot = Join-Path $repositoryRoot 'frontend'

if (-not $AndroidSdk) {
    $AndroidSdk = Join-Path $env:LOCALAPPDATA 'Android\Sdk'
}
if (-not (Test-Path -LiteralPath $AndroidSdk -PathType Container)) {
    throw "Android SDK not found: $AndroidSdk"
}

if (-not $JavaHome) {
    $javaCandidates = @(
        'D:\Program Files\Android\Android Studio\jbr',
        (Join-Path $env:ProgramFiles 'Android\Android Studio\jbr')
    )
    $JavaHome = $javaCandidates | Where-Object {
        Test-Path -LiteralPath (Join-Path $_ 'bin\java.exe') -PathType Leaf
    } | Select-Object -First 1
}
if (-not $JavaHome -or -not (Test-Path -LiteralPath (Join-Path $JavaHome 'bin\java.exe') -PathType Leaf)) {
    throw 'Android Studio JBR 21 was not found. Pass -JavaHome explicitly.'
}

$env:JAVA_HOME = $JavaHome
$env:ANDROID_HOME = $AndroidSdk
$env:ANDROID_SDK_ROOT = $AndroidSdk

Push-Location $frontendRoot
try {
    & npm.cmd audit --audit-level=high
    if ($LASTEXITCODE -ne 0) { throw 'npm audit failed.' }

    & npm.cmd test -- --reporter=dot
    if ($LASTEXITCODE -ne 0) { throw 'Frontend test suite failed.' }

    & npm.cmd run build:app
    if ($LASTEXITCODE -ne 0) { throw 'Production build or Capacitor sync failed.' }

    $distBytes = (Get-ChildItem -LiteralPath (Join-Path $frontendRoot 'dist') -File -Recurse |
        Measure-Object -Property Length -Sum).Sum
    if ($distBytes -ge 2MB) {
        throw "Frontend dist is $distBytes bytes; the strict budget is <2 MiB."
    }

    $gradleArguments = @(':app:assembleDebug', '--no-daemon', '--console=plain')
    if ($Offline) { $gradleArguments += '--offline' }
    Push-Location (Join-Path $frontendRoot 'android')
    try {
        & '.\gradlew.bat' @gradleArguments
        if ($LASTEXITCODE -ne 0) { throw 'Android debug APK build failed.' }
    } finally {
        Pop-Location
    }

    $apk = Join-Path $frontendRoot 'android\app\build\outputs\apk\debug\app-debug.apk'
    if (-not (Test-Path -LiteralPath $apk -PathType Leaf)) { throw 'Android APK was not produced.' }

    $aapt = Join-Path $AndroidSdk 'build-tools\35.0.0\aapt.exe'
    if (-not (Test-Path -LiteralPath $aapt -PathType Leaf)) { throw "aapt not found: $aapt" }
    $badging = & $aapt dump badging $apk
    if ($LASTEXITCODE -ne 0 -or $badging[0] -notmatch "package: name='com\.ruijui\.yoga'") {
        throw 'APK package id does not match com.ruijui.yoga.'
    }

    $hash = (Get-FileHash -LiteralPath $apk -Algorithm SHA256).Hash
    Write-Output 'phase13_frontend=passed'
    Write-Output "dist_bytes=$distBytes"
    Write-Output "apk=$apk"
    Write-Output "apk_sha256=$hash"
} finally {
    Pop-Location
}
