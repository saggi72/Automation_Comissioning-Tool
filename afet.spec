# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for AFET (one-folder build).

Build: pyinstaller afet.spec
Output: dist/AFET/AFET.exe
"""

from pathlib import Path

from PyInstaller.utils.hooks import collect_data_files

ROOT = Path(SPECPATH)  # noqa: F821 - provided by PyInstaller

migrations_dir = ROOT / "afet" / "infrastructure" / "db" / "migrations"
datas = [
    (str(migrations_dir), "afet/infrastructure/db/migrations"),
]
datas += collect_data_files("qtawesome")

hiddenimports = [
    "afet.infrastructure.db.migrations.env",
    "openpyxl",
    "reportlab",
    "psutil",
]

version_file = ROOT / "scripts" / "version_info.txt"

a = Analysis(  # noqa: F821
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "numpy", "pandas"],
    noarchive=False,
)
pyz = PYZ(a.pure)  # noqa: F821

exe = EXE(  # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="AFET",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    icon=str(ROOT / "assets" / "afet.ico") if (ROOT / "assets" / "afet.ico").exists() else None,
    version=str(version_file) if version_file.exists() else None,
)

coll = COLLECT(  # noqa: F821
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="AFET",
)
