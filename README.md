# Android Control Center

Panel de escritorio en **Python + PySide6** para administrar dispositivos Android propios mediante **ADB** y **scrcpy**.

## Qué hace

- Lista dispositivos ADB (USB / Wi‑Fi) con auto-refresh
- Lanza y cierra **scrcpy** por dispositivo (multi-sesión con `QProcess`)
- Push / pull de archivos, instalación de APK
- Dump de logcat y reboot
- Activa ADB over TCP/IP y conecta por Wi‑Fi
- **Live / Ventas:** sincroniza la granja con el backend de este repo y declara lives (enlace WhatsApp)

## Requisitos

| Herramienta | Uso |
|---|---|
| Python 3.8+ | Runtime |
| ADB (platform-tools) | Comandos al dispositivo |
| scrcpy | Espejo de pantalla |
| PySide6, psutil | UI y procesos |

## Instalación rápida

```powershell
cd "e:\laragon\www\vendedor tiktok\android_control_center"
.\.venv\Scripts\Activate.ps1
# si el venv no existe:
# python -m venv .venv
# pip install --trusted-host pypi.org --trusted-host files.pythonhosted.org -r requirements.txt

python scripts\check_env.py
python main.py
```

### Si scrcpy no está en el PATH

Creá el archivo `%USERPROFILE%\.android_control_center\config.json`:

```json
{
  "scrcpy_path": "D:\\\\scrcpy\\\\scrcpy.exe",
  "adb_path": null,
  "remote_default_dir": "/sdcard/Download",
  "auto_refresh_seconds": 5,
  "scrcpy": {
    "max_size": 1280,
    "bit_rate": "4M",
    "always_on_top": false,
    "stay_awake": true,
    "turn_screen_off": false
  }
}
```

## Estructura

```text
android_control_center/
├── main.py
├── requirements.txt
├── app/
│   ├── config.py                 # Persistencia de opciones
│   ├── core/adb.py               # API ADB (subprocess)
│   ├── services/scrcpy_manager.py# Sesiones scrcpy (QProcess)
│   ├── ui/main_window.py         # Interfaz por pestañas
│   └── utils/                    # PATH search + env check
├── docs/
│   ├── ARCHITECTURE.md
│   └── CONCEPTS.md
└── scripts/
    ├── check_env.py
    └── setup_env.ps1
```

## Documentación

- [Instalación en otra PC](docs/INSTALL_OTRA_PC.md)
- [Pasar la granja a otra persona (con ventas)](../docs/pasar-granja-otra-persona.md)
- [Generar .exe / instalador](docs/BUILD_EXE.md)
- [Arquitectura](docs/ARCHITECTURE.md)
- [Conceptos ADB / Qt](docs/CONCEPTS.md)

## Licencia de uso

Pensado para dispositivos que controlás con autorización (desarrollo, QA, soporte). No uses ADB/scrcpy sobre equipos ajenos sin permiso.
