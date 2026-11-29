"""Comprobación rápida del entorno (Python, ADB, scrcpy, librerías)."""

from __future__ import annotations

import importlib.util
import sys
from dataclasses import dataclass
from typing import List

from app.config import AppConfig
from app.utils.paths import which_or_search


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def run_checks() -> List[CheckResult]:
    cfg = AppConfig.load()
    results: List[CheckResult] = []

    py_ok = sys.version_info >= (3, 8)
    results.append(
        CheckResult(
            "Python",
            py_ok,
            f"{sys.version.split()[0]} (se requiere 3.8+)",
        )
    )

    adb = which_or_search("adb", cfg.adb_path)
    results.append(CheckResult("ADB", bool(adb), adb or "No encontrado"))

    scrcpy = which_or_search("scrcpy", cfg.scrcpy_path)
    results.append(CheckResult("scrcpy", bool(scrcpy), scrcpy or "No encontrado"))

    for module in ("PySide6", "psutil"):
        results.append(
            CheckResult(
                module,
                _has_module(module),
                "Instalado" if _has_module(module) else f"Falta: pip install {module}",
            )
        )

    return results


def print_report() -> int:
    results = run_checks()
    width = max(len(r.name) for r in results)
    print("=== Android Control Center — chequeo de entorno ===\n")
    for result in results:
        mark = "OK" if result.ok else "FALTA"
        print(f"[{mark:<5}] {result.name:<{width}}  {result.detail}")

    pending = [r for r in results if not r.ok]
    print()
    if pending:
        print(f"Pendiente: {', '.join(r.name for r in pending)}")
        if any(r.name == "scrcpy" for r in pending):
            print(
                "Tip: creá ~/.android_control_center/config.json con "
                '{"scrcpy_path": "C:\\\\ruta\\\\a\\\\scrcpy.exe"}'
            )
        return 1

    print("Entorno listo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(print_report())
