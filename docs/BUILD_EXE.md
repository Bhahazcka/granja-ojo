# Generar .exe e instalador de la granja

Sí: se puede entregar **Android Control Center** como programa Windows, sin que la otra persona instale Python.

Hay dos formatos:

| Qué le das | Cómo se usa |
|------------|-------------|
| Carpeta portable `AndroidControlCenter\` con el `.exe` | Descomprime y hace doble clic. Es lo más simple. |
| `AndroidControlCenter-Setup.exe` | Instalador (acceso directo en Inicio/escritorio). Requiere [Inno Setup](https://jrsoftware.org/isinfo.php) en **tu** PC para generarlo. |

ADB y scrcpy **no son Python**: el script de build intenta **copiarlos** a `vendor\adb` y `vendor\scrcpy` si los encuentra en tu máquina. Si no están, la otra persona igual necesita ADB/scrcpy (o volvés a buildear cuando sí los tengas).

---

## En tu PC (generar)

En PowerShell, carpeta `android_control_center`:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup_env.ps1
.\scripts\build_exe.ps1
```

Salida:

```text
dist\AndroidControlCenter\AndroidControlCenter.exe
```

Zippeá **toda** la carpeta `dist\AndroidControlCenter` (no solo el exe: Qt va en archivos al lado).

Instalador (opcional), con Inno Setup instalado:

```powershell
& "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss
```

Queda `dist\AndroidControlCenter-Setup.exe`.

---

## Qué NO hace el .exe

- No incluye el **backend** de ventas (pedidos/WhatsApp). Eso sigue aparte.
- No inicia el live de TikTok solo. El live se hace en el celular.
- Windows Defender a veces marca PyInstaller a la primera. Si pasa: “Más información → Ejecutar de todas formas”, o firmar el exe más adelante (certificado de código, de pago).

---

## En la PC de la otra persona

1. Extrae el ZIP (o corre el Setup).
2. `AndroidControlCenter.exe`
3. Celular USB + depuración.
4. **Live / Ventas:** URL del backend y Farm API key.
