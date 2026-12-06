# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

project_root = Path(SPECPATH).resolve()
catalog_path = project_root / "resources" / "core-rule-catalog.json"
if not catalog_path.is_file():
    raise FileNotFoundError(
        f"Missing permanent CORE rule catalog: {catalog_path}. "
        "Regenerate and commit the catalog before building the standalone app."
    )
dependencies_path = project_root / "resources" / "sdtm-domain-dependencies.json"
if not dependencies_path.is_file():
    raise FileNotFoundError(f"Missing SDTM domain dependencies: {dependencies_path}")
catalog_datas = [(str(path), "resources") for path in (catalog_path, dependencies_path)]

a = Analysis(
    [str(project_root / "run_cdisc.py")],
    pathex=[str(project_root / "src")],
    binaries=[],
    datas=[
        (str(project_root / "assets" / "CDISC-Rules-Checker.ico"), "assets"),
        *catalog_datas,
    ],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=["tkinter", "matplotlib", "notebook", "IPython"],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="CDISC-Rules-Checker",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=[str(project_root / "assets" / "CDISC-Rules-Checker.ico")],
)

bundle = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="CDISC-Rules-Checker",
)
