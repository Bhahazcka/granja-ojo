"""Resolución de binarios externos (ADB / scrcpy)."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path
from typing import Iterable, Optional


def application_dir() -> Path:
    """Carpeta del .exe (PyInstaller) o raíz del proyecto (código fuente)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[2]


def _candidate_dirs() -> Iterable[Path]:
    home = Path.home()
    root = application_dir()
    env_paths = os.environ.get("PATH", "").split(os.pathsep)
    extras = [
        root,
        root / "vendor",
        root / "vendor" / "adb",
        root / "vendor" / "scrcpy",
        root / "platform-tools",
        Path(r"C:\\scrcpy"),
        Path(r"C:\\scrcpy-win64-v4.1"),
        Path(r"D:\\scrcpy"),
        Path(r"E:\\scrcpy"),
        home / "Downloads",
        home / "Desktop",
        home / "Documents",
        home / "AppData" / "Local" / "Android" / "Sdk" / "platform-tools",
        home / "AppData" / "Local" / "scrcpy",
    ]
    yield root
    for item in env_paths:
        if item:
            yield Path(item)
    yield from extras


def which_or_search(name: str, configured: Optional[str] = None) -> Optional[str]:
    """Busca un ejecutable: ruta configurada → PATH → carpetas habituales."""
    if configured:
        path = Path(configured)
        if path.is_file():
            return str(path)

    found = shutil.which(name)
    if found:
        return found

    exe = f"{name}.exe" if os.name == "nt" else name
    for directory in _candidate_dirs():
        try:
            if not directory.exists():
                continue
            direct = directory / exe
            if direct.is_file():
                return str(direct)
            # Búsqueda superficial (1 nivel) en carpetas de descargas
            if directory.name.lower() in {"downloads", "desktop", "documents", "scrcpy"}:
                for child in directory.iterdir():
                    candidate = child / exe if child.is_dir() else child
                    if candidate.is_file() and candidate.name.lower() == exe.lower():
                        return str(candidate)
        except OSError:
            continue
    return None
