# Conceptos: ADB desde Python y UI con PySide6

## 1. ADB es un CLI

ADB no es una librería Python: se controla ejecutando el binario `adb`.

```python
subprocess.run(["adb", "devices", "-l"], capture_output=True, text=True, check=True)
```

En este proyecto eso queda encapsulado en `AdbClient`.

## 2. Listar dispositivos

`adb devices -l` devuelve algo como:

```text
List of devices attached
R58M12ABCDE device product:… model:Pixel_7 device:… transport_id:1
192.168.1.50:5555 device …
```

Reglas:

- Se ignora la cabecera
- Solo `state == device` está listo para comandos
- Estados comunes: `device`, `offline`, `unauthorized`

## 3. Comandos útiles (API del proyecto)

| Acción | Método | Equivalente ADB |
|---|---|---|
| Enviar archivo | `adb.push(serial, local, remote)` | `adb -s S push local remote` |
| Descargar | `adb.pull(serial, remote, local)` | `adb -s S pull remote local` |
| Instalar APK | `adb.install(serial, apk)` | `adb -s S install -r apk` |
| Logcat dump | `adb.logcat_dump(serial)` | `adb -s S logcat -d` |
| Reinicio | `adb.reboot(serial)` | `adb -s S reboot` |
| TCP/IP | `adb.enable_tcpip(serial, 5555)` | `adb -s S tcpip 5555` |
| Wi‑Fi | `adb.connect("IP:5555")` | `adb connect IP:5555` |

Rutas remotas típicas: `/sdcard/` o `/sdcard/Download/`.

## 4. Por qué scrcpy usa QProcess

`subprocess.run(["scrcpy", ...])` **bloquearía** la GUI hasta cerrar la ventana del espejo.

`QProcess`:

- Arranca scrcpy en background
- Emite señales al terminar o fallar
- Permite `terminate()` / `kill()` desde un botón

scrcpy abre una ventana nativa del SO. Integrarla *dentro* de un widget Qt (embed) es opcional y avanzado (Win32 `SetParent`, etc.); esta versión lo lanza como ventana externa.

## 5. Flujo ADB over Wi‑Fi

1. Conectar por USB
2. **Activar ADB TCP/IP** → `adb -s SERIAL tcpip 5555`
3. Desconectar USB
4. **Conectar por Wi‑Fi** → `adb connect IP:5555`
5. El dispositivo aparece en la lista y scrcpy funciona igual

Ambos equipos deben estar en la misma red LAN.

## 6. Buenas prácticas aplicadas

- Serial siempre explícito (`-s`) cuando hay varios dispositivos
- Timeouts en operaciones de red/archivo
- Confirmación antes de `reboot`
- Auto-refresh de lista sin perder la selección
- Errores al usuario con `QMessageBox` + detalle en el panel de log
