# Construye dist\AndroidControlCenter\AndroidControlCenter.exe
# Uso (PowerShell, en android_control_center):
#   Set-ExecutionPolicy -Scope Process Bypass
#   .\scripts\build_exe.ps1

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "ERROR: no hay .venv. Ejecutá primero .\scripts\setup_env.ps1" -ForegroundColor Red
    exit 1
}

Write-Host "==> Instalando PyInstaller..." -ForegroundColor Cyan
& $Python -m pip install --upgrade pyinstaller --trusted-host pypi.org --trusted-host files.pythonhosted.org

Write-Host "==> Empaquetando (puede tardar varios minutos)..." -ForegroundColor Cyan
& $Python -m PyInstaller --noconfirm --clean AndroidControlCenter.spec
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$Dist = Join-Path $Root "dist\AndroidControlCenter"
$VendorAdb = Join-Path $Dist "vendor\adb"
$VendorScrcpy = Join-Path $Dist "vendor\scrcpy"

function Copy-ToolDir($SourceDir, $DestDir, $Pattern) {
    if (-not (Test-Path $SourceDir)) { return $false }
    New-Item -ItemType Directory -Force -Path $DestDir | Out-Null
    Copy-Item -Path (Join-Path $SourceDir $Pattern) -Destination $DestDir -Force -ErrorAction SilentlyContinue
    return $true
}

# ADB: PATH o platform-tools habitual
$adb = Get-Command adb -ErrorAction SilentlyContinue
if ($adb) {
    $adbDir = Split-Path $adb.Source
    Write-Host "Copiando ADB desde $adbDir"
    New-Item -ItemType Directory -Force -Path $VendorAdb | Out-Null
    Copy-Item -Path (Join-Path $adbDir "*") -Destination $VendorAdb -Force
}

# scrcpy: PATH o carpeta típica
$scrcpy = Get-Command scrcpy -ErrorAction SilentlyContinue
$scrcpyDir = $null
if ($scrcpy) {
    $scrcpyDir = Split-Path $scrcpy.Source
} elseif (Test-Path "C:\scrcpy-win64-v4.1\scrcpy.exe") {
    $scrcpyDir = "C:\scrcpy-win64-v4.1"
}
if ($scrcpyDir) {
    Write-Host "Copiando scrcpy desde $scrcpyDir"
    New-Item -ItemType Directory -Force -Path $VendorScrcpy | Out-Null
    Copy-Item -Path (Join-Path $scrcpyDir "*") -Destination $VendorScrcpy -Force
}

$readme = @"
Android Control Center
======================

1. Ejecutá AndroidControlCenter.exe
2. Enchufá el celular con depuración USB
3. Pestaña Live / Ventas: URL del backend y Farm API key

Si el teléfono no aparece, en esta misma carpeta tiene que existir
vendor\adb\adb.exe y vendor\scrcpy\scrcpy.exe (el script de build los copia
si estaban en la PC que generó el exe).
"@
Set-Content -Path (Join-Path $Dist "LEEME.txt") -Value $readme -Encoding UTF8

Write-Host ""
Write-Host "Listo: $Dist\AndroidControlCenter.exe" -ForegroundColor Green
Write-Host "Podés zippear toda la carpeta dist\AndroidControlCenter y mandársela."
Write-Host "Para un instalador Setup.exe: instalá Inno Setup y compilá installer.iss"
