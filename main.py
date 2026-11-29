"""Punto de entrada de Android Control Center."""

from __future__ import annotations

import sys
from pathlib import Path

try:
    from PySide6.QtWidgets import QApplication
except ModuleNotFoundError:
    venv_py = Path(__file__).resolve().parent / ".venv" / "Scripts" / "python.exe"
    sys.stderr.write(
        "PySide6 no está en este Python.\n"
        "Usá el entorno del proyecto:\n"
        f"  {venv_py} main.py\n"
        "o ejecutá run.bat\n"
    )
    raise SystemExit(1) from None

from app import __version__
from app.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Android Control Center")
    app.setApplicationVersion(__version__)
    app.setOrganizationName("AndroidControlCenter")

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
