# Configura el entorno en esta PC (venv + deps + scrcpy).
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Test-Command($Name) {
    return [bool](Get-Command $Name -ErrorAction SilentlyContinue)
}

Write-Host "=== Android Control Center — setup ===" -ForegroundColor Cyan
Write-Host "Proyecto: $Root"
Write-Host ""

# --- Python ---
if (-not (Test-Command "python")) {
    Write-Host "ERROR: Python no esta en el PATH." -ForegroundColor Red
    Write-Host "Instalalo desde https://www.python.org/downloads/ (marca Add to PATH)."
    exit 1
}
$pyVer = & python --version 2>&1
Write-Host "Python: $pyVer"

# --- ADB ---
if (Test-Command "adb") {
    Write-Host "ADB: OK ($((Get-Command adb).Source))"
} else {
    Write-Host "AVISO: ADB no esta en el PATH." -ForegroundColor Yellow
    Write-Host "Descarga platform-tools y agrega la carpeta al PATH."
}

# --- venv ---
Write-Host ""
Write-Host "==> Creando venv (.venv) si no existe..."
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

$Python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $Python)) {
    Write-Host "ERROR: no se pudo crear el venv." -ForegroundColor Red
    exit 1
}

Write-Host "==> Instalando dependencias..."
& $Python -m pip install --upgrade pip --trusted-host pypi.org --trusted-host files.pythonhosted.org
& $Python -m pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt

# --- scrcpy path / config ---
$ConfigDir = Join-Path $env:USERPROFILE ".android_control_center"
$ConfigFile = Join-Path $ConfigDir "config.json"
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null

$scrcpyPath = $null
if (Test-Command "scrcpy") {
    $scrcpyPath = (Get-Command scrcpy).Source
} elseif (Test-Path "C:\scrcpy-win64-v4.1\scrcpy.exe") {
    $scrcpyPath = "C:\scrcpy-win64-v4.1\scrcpy.exe"
}

if (-not $scrcpyPath) {
    Write-Host ""
    Write-Host "scrcpy no detectado en PATH." -ForegroundColor Yellow
    $inputPath = Read-Host "Ruta completa a scrcpy.exe (Enter para omitir)"
    if ($inputPath -and (Test-Path $inputPath)) {
        $scrcpyPath = $inputPath
    }
}

if ($scrcpyPath) {
    $cfg = @{
        scrcpy_path          = $scrcpyPath
        adb_path             = $null
        remote_default_dir   = "/sdcard/Download"
        auto_refresh_seconds = 5
        scrcpy               = @{
            max_size         = 1280
            bit_rate         = "4M"
            always_on_top    = $false
            stay_awake       = $true
            turn_screen_off  = $false
        }
    }
    $cfg | ConvertTo-Json -Depth 5 | Set-Content -Path $ConfigFile -Encoding UTF8
    Write-Host "Config guardada: $ConfigFile"
    Write-Host "scrcpy_path = $scrcpyPath"
} else {
    Write-Host "AVISO: sin scrcpy configurado. La app arrancara, pero el espejo no funcionara." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "==> Chequeo de entorno..."
& $Python "scripts\check_env.py"
$checkCode = $LASTEXITCODE

Write-Host ""
Write-Host "Para iniciar:" -ForegroundColor Green
Write-Host "  .\.venv\Scripts\Activate.ps1"
Write-Host "  python main.py"
Write-Host ""
Write-Host "O directamente:"
Write-Host "  .\.venv\Scripts\python.exe main.py"

exit $checkCode
