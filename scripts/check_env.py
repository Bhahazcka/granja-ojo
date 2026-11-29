"""Ejecuta el chequeo de entorno desde la raíz del proyecto."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.utils.env_check import print_report


if __name__ == "__main__":
    raise SystemExit(print_report())
