"""Compatibilidad: resolución de scrcpy sin Qt.

La gestión de sesiones en runtime usa app.services.scrcpy_manager.ScrcpyManager.
"""

from __future__ import annotations

from typing import Optional

from app.utils.paths import which_or_search

# Alias histórico para imports antiguos
ScrcpyError = RuntimeError


def resolve_scrcpy(configured: Optional[str] = None) -> Optional[str]:
    return which_or_search("scrcpy", configured)
