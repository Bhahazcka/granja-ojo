# Instalacion en otra PC (Windows)

## Que copiar

Copia la carpeta del proyecto **sin** `.venv` (ese entorno es de la PC actual).

Puedes copiar todo menos:
- `.venv/`
- `__pycache__/`
- `*.pyc`

Lo esencial:
- `main.py`
- `app/`
- `scripts/`
- `requirements.txt`
- `README.md`
- `docs/`
- `config.example.json`

## Requisitos en la PC nueva

1. **Python 3.8+**  
   https://www.python.org/downloads/  
   Durante la instalacion marca **Add python.exe to PATH**.

2. **ADB (platform-tools)** en el PATH  
   https://developer.android.com/studio/releases/platform-tools  
   Extrae y agrega la carpeta al PATH del sistema.

3. **scrcpy**  
   https://github.com/Genymobile/scrcpy/releases  
   Ejemplo: `C:\scrcpy-win64-v4.1\`

## Instalacion automatica

En PowerShell, dentro de la carpeta del proyecto:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_env.ps1
```

El script:
- crea `.venv`
- instala PySide6 y psutil
- te pide la ruta de `scrcpy.exe` si no esta en PATH
- guarda config en `%USERPROFILE%\.android_control_center\config.json`
- ejecuta el chequeo de entorno

## Arranque

```powershell
cd RUTA\android_control_center
.\.venv\Scripts\Activate.ps1
python main.py
```

O sin activar el venv:

```powershell
.\.venv\Scripts\python.exe main.py
```

## Checklist rapido

- [ ] Python instalado (`python --version`)
- [ ] `adb version` funciona
- [ ] Existe `scrcpy.exe` (PATH o config.json)
- [ ] `.\scripts\setup_env.ps1` termino OK
- [ ] Telefono con Depuracion USB
- [ ] `adb devices` muestra `device`

## Nota

No copies `.venv` entre PCs: en Windows suele romper por rutas absolutas. Siempre recrealo con `setup_env.ps1`.
