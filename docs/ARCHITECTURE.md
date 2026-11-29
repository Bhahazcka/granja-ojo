# Arquitectura

## Objetivo

Separar responsabilidades para que la UI no conozca detalles de ADB y para que scrcpy (proceso largo) no congele la interfaz.

## Capas

```text
┌─────────────────────────────────────────────┐
│  UI  (PySide6)                              │
│  app/ui/main_window.py                      │
│  - pestañas, diálogos, log panel            │
└───────────────────┬─────────────────────────┘
                    │
        ┌───────────┴────────────┐
        ▼                        ▼
┌──────────────────┐   ┌──────────────────────┐
│ AdbClient        │   │ ScrcpyManager        │
│ app/core/adb.py  │   │ app/services/…       │
│ subprocess.run   │   │ QProcess asíncrono   │
└────────┬─────────┘   └──────────┬───────────┘
         │                        │
         ▼                        ▼
      adb.exe                  scrcpy.exe
         │                        │
         └──────────┬─────────────┘
                    ▼
            Dispositivo Android
```

## Decisiones de diseño

### 1. `AdbClient` como fachada

Todos los comandos (`devices`, `push`, `pull`, `install`, `logcat`, `reboot`, `tcpip`, `connect`) pasan por un único cliente.

Beneficios:

- Timeouts centralizados
- Errores homogéneos (`AdbError`)
- Fácil de testear / mockear
- Targeting por `-s serial` en un solo lugar

### 2. `subprocess.run` vs `QProcess`

| Caso | Herramienta | Motivo |
|---|---|---|
| push / pull / install / logcat / devices | `subprocess.run` | Cortos; el bloqueo es aceptable |
| scrcpy | `QProcess` | Larga duración; UI debe seguir respondiendo |

### 3. Una sesión scrcpy por serial

`ScrcpyManager` mantiene un `dict[serial → QProcess]`.

- Permite varios espejos a la vez
- Cierre selectivo o masivo
- Señales Qt (`started`, `stopped`, `failed`) para actualizar UI sin polling

### 4. Configuración persistente

`~/.android_control_center/config.json` guarda:

- Rutas custom de `adb` / `scrcpy` (útil si no están en PATH)
- Opciones de espejo (max-size, bitrate)
- Directorio remoto por defecto

### 5. Resolución de binarios

`app/utils/paths.py` busca en este orden:

1. Ruta del config
2. `PATH` del sistema
3. Carpetas habituales (Downloads, Desktop, Sdk/platform-tools, etc.)

## Flujo típico de UI

1. Timer / botón **Actualizar** → `AdbClient.devices()`
2. Usuario selecciona serial en `QListWidget` (`Qt.UserRole`)
3. Acción (push, scrcpy, logcat…) → valida selección → ejecuta servicio
4. Resultado → panel de log + `QMessageBox` si hay error

## Extensiones previstas

- Miniaturas periódicas (`adb exec-out screencap`)
- Logcat en streaming con `QProcess` + señales `readyRead`
- Diálogo de opciones scrcpy por dispositivo
- Túnel SSH/VPN (paramiko) para ADB remoto
