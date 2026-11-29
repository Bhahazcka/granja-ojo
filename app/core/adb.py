"""Cliente ADB profesional basado en subprocess."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence

from app.utils.paths import which_or_search


@dataclass(frozen=True)
class AdbDevice:
    serial: str
    state: str
    model: str = ""
    product: str = ""
    transport_id: str = ""
    device: str = ""

    @property
    def is_ready(self) -> bool:
        return self.state == "device"

    @property
    def label(self) -> str:
        bits = [self.serial, f"[{self.state}]"]
        if self.model:
            bits.append(self.model)
        return "  ".join(bits)


class AdbError(RuntimeError):
    """Fallo al localizar o ejecutar ADB."""


class AdbClient:
    """Encapsula comandos ADB con timeouts, serial targeting y errores claros."""

    def __init__(self, adb_path: Optional[str] = None) -> None:
        self.adb_path = which_or_search("adb", adb_path)
        if not self.adb_path:
            raise AdbError(
                "ADB no encontrado. Instalá platform-tools y agregalo al PATH "
                "o configurá adb_path en ~/.android_control_center/config.json"
            )

    def run(
        self,
        *args: str,
        serial: Optional[str] = None,
        timeout: Optional[int] = 60,
        check: bool = True,
    ) -> subprocess.CompletedProcess[str]:
        cmd: List[str] = [self.adb_path]
        if serial:
            cmd.extend(["-s", serial])
        cmd.extend(args)

        try:
            completed = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
                encoding="utf-8",
                errors="replace",
            )
        except FileNotFoundError as exc:
            raise AdbError(f"No se pudo ejecutar ADB: {self.adb_path}") from exc
        except subprocess.TimeoutExpired as exc:
            raise AdbError(f"Timeout ({timeout}s): {' '.join(cmd)}") from exc

        if check and completed.returncode != 0:
            detail = (completed.stderr or completed.stdout or "").strip()
            raise AdbError(detail or f"ADB falló ({completed.returncode}): {' '.join(cmd)}")
        return completed

    def run_text(self, *args: str, serial: Optional[str] = None, timeout: int = 60) -> str:
        return (self.run(*args, serial=serial, timeout=timeout).stdout or "").strip()

    def version(self) -> str:
        return self.run_text("version")

    _DEVICE_STATES = {
        "device",
        "offline",
        "unauthorized",
        "no",
        "connecting",
        "authorizing",
        "recovery",
        "sideload",
        "bootloader",
    }

    def devices(self, ready_only: bool = False) -> List[AdbDevice]:
        output = self.run_text("devices", "-l")
        devices: List[AdbDevice] = []

        for line in output.splitlines():
            line = line.strip()
            if not line or line.lower().startswith("list of devices"):
                continue
            if line.startswith("*"):  # mensajes del daemon
                continue

            parts = line.split()
            if len(parts) < 2:
                continue

            serial, state = parts[0], parts[1]
            # "no permissions" u otros estados compuestos
            if state == "no" and len(parts) >= 3 and parts[2].startswith("permissions"):
                state = "no permissions"
            if state not in self._DEVICE_STATES and not state.startswith("no"):
                continue

            meta = {}
            for token in parts[2:]:
                if ":" in token:
                    key, value = token.split(":", 1)
                    meta[key] = value

            device = AdbDevice(
                serial=serial,
                state=state,
                model=meta.get("model", ""),
                product=meta.get("product", ""),
                transport_id=meta.get("transport_id", ""),
                device=meta.get("device", ""),
            )
            if ready_only and not device.is_ready:
                continue
            devices.append(device)
        return devices
    def serials(self, ready_only: bool = True) -> List[str]:
        return [d.serial for d in self.devices(ready_only=ready_only)]

    def push(self, serial: str, local_path: str, remote_path: str) -> str:
        local = Path(local_path)
        if not local.is_file():
            raise AdbError(f"Archivo local inexistente: {local_path}")
        return self.run_text("push", str(local), remote_path, serial=serial, timeout=300)

    def pull(self, serial: str, remote_path: str, local_path: str) -> str:
        return self.run_text("pull", remote_path, local_path, serial=serial, timeout=300)

    def install(self, serial: str, apk_path: str, replace: bool = True) -> str:
        apk = Path(apk_path)
        if not apk.is_file():
            raise AdbError(f"APK inexistente: {apk_path}")
        args: List[str] = ["install"]
        if replace:
            args.append("-r")
        args.append(str(apk))
        return self.run_text(*args, serial=serial, timeout=300)

    def logcat_dump(self, serial: str, clear_first: bool = False) -> str:
        if clear_first:
            self.run("logcat", "-c", serial=serial, check=False)
        completed = self.run("logcat", "-d", serial=serial, timeout=60)
        return completed.stdout or ""

    def reboot(self, serial: str, mode: Optional[str] = None) -> None:
        args: Sequence[str] = ("reboot",) if not mode else ("reboot", mode)
        self.run(*args, serial=serial, timeout=30)

    def enable_tcpip(self, serial: str, port: int = 5555) -> str:
        return self.run_text("tcpip", str(port), serial=serial)

    def connect(self, host_port: str) -> str:
        return self.run_text("connect", host_port, timeout=20)

    def disconnect(self, host_port: Optional[str] = None) -> str:
        if host_port:
            return self.run_text("disconnect", host_port, check=False)
        return self.run_text("disconnect", check=False)

    def shell(self, serial: str, *command: str, timeout: int = 60) -> str:
        return self.run_text("shell", *command, serial=serial, timeout=timeout)
