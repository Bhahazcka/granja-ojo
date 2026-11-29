"""Gestión de sesiones scrcpy con QProcess (no bloquea la UI)."""

from __future__ import annotations

from typing import Dict, List, Optional

from PySide6.QtCore import QObject, QProcess, Signal

from app.config import ScrcpyOptions
from app.utils.paths import which_or_search


class ScrcpyError(RuntimeError):
    """Error al localizar o controlar scrcpy."""


class ScrcpyManager(QObject):
    """Una sesión scrcpy por serial, controlada de forma asíncrona."""

    started = Signal(str)
    stopped = Signal(str, int)
    failed = Signal(str, str)

    def __init__(
        self,
        scrcpy_path: Optional[str] = None,
        options: Optional[ScrcpyOptions] = None,
        parent: Optional[QObject] = None,
    ) -> None:
        super().__init__(parent)
        self.scrcpy_path = which_or_search("scrcpy", scrcpy_path)
        self.options = options or ScrcpyOptions()
        self._processes: Dict[str, QProcess] = {}

    def is_available(self) -> bool:
        return bool(self.scrcpy_path)

    def is_running(self, serial: str) -> bool:
        process = self._processes.get(serial)
        return process is not None and process.state() != QProcess.NotRunning

    def active_serials(self) -> List[str]:
        return [s for s in self._processes if self.is_running(s)]

    def start(self, serial: str, extra_args: Optional[List[str]] = None) -> None:
        if not self.scrcpy_path:
            raise ScrcpyError(
                "scrcpy no encontrado. Agregalo al PATH o configurá scrcpy_path "
                "en ~/.android_control_center/config.json"
            )
        if self.is_running(serial):
            raise ScrcpyError(f"Ya hay scrcpy activo para {serial}")

        process = QProcess(self)
        process.setProgram(self.scrcpy_path)
        args = [
            "--serial",
            serial,
            "--window-title",
            f"Android Control Center — {serial}",
            *self.options.to_args(),
        ]
        if extra_args:
            args.extend(extra_args)
        process.setArguments(args)
        process.finished.connect(
            lambda code, _status, s=serial: self._on_finished(s, code)
        )
        process.errorOccurred.connect(
            lambda error, s=serial, p=process: self._on_error(s, error, p)
        )

        self._processes[serial] = process
        process.start()
        if not process.waitForStarted(5000):
            self._processes.pop(serial, None)
            err = process.errorString() or "no se pudo iniciar"
            raise ScrcpyError(f"No se pudo iniciar scrcpy: {err}")

        self.started.emit(serial)

    def stop(self, serial: str) -> None:
        process = self._processes.get(serial)
        if not process:
            return
        if process.state() != QProcess.NotRunning:
            process.terminate()
            if not process.waitForFinished(3000):
                process.kill()
                process.waitForFinished(2000)

    def stop_all(self) -> None:
        for serial in list(self._processes):
            self.stop(serial)

    def _on_finished(self, serial: str, code: int) -> None:
        self._processes.pop(serial, None)
        self.stopped.emit(serial, code)

    def _on_error(self, serial: str, error: QProcess.ProcessError, process: QProcess) -> None:
        if error == QProcess.FailedToStart:
            self._processes.pop(serial, None)
            self.failed.emit(serial, process.errorString() or "FailedToStart")
