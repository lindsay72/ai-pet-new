# -*- mode: python ; coding: utf-8 -*-

import os

project_dir = os.path.abspath(SPECPATH)

a = Analysis(
    ['desktop_pet_pyqt.py'],
    pathex=[project_dir],
    binaries=[],
    datas=[
        ('pet_transparent.png', '.'),
        ('emotions', 'emotions'),
    ],
    hiddenimports=[
        'PyQt5.sip',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='乘黄桌面宠物',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
