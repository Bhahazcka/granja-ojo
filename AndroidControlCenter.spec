# -*- mode: python ; coding: utf-8 -*-
"""Empaquetado de Android Control Center (PySide6)."""

from PyInstaller.utils.hooks import collect_all

datas = []
binaries = []
hiddenimports = [
    "app",
    "app.ui.main_window",
    "app.ui.styles",
    "app.core.adb",
    "app.services.scrcpy_manager",
    "app.services.farm_bridge",
    "app.config",
]

for pkg in ("PySide6", "shiboken6", "psutil"):
    collected = collect_all(pkg)
    datas += collected[0]
    binaries += collected[1]
    hiddenimports += collected[2]

a = Analysis(
    ["main.py"],
    pathex=[],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AndroidControlCenter",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="AndroidControlCenter",
)
