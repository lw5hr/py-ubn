# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['ubn_checker\\app\\main.py'],
    pathex=['ubn_checker'],
    binaries=[],
    datas=[('ubn_checker\\resources\\ubn_checker.ico', 'resources')],
    hiddenimports=[
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        'PyQt6.sip'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtGui',
        'PyQt5.QtWidgets',
        'tkinter',
        'matplotlib.backends._backend_tk',
        # Installed in the dev venv but not used by the app: keep them out of the exe.
        'PySide6',
        'PySide2',
        'scipy',
        'pyarrow',
        'plotly',
        'IPython',
        'jedi',
        'parso',
        'zmq',
        'pytest',
        'psycopg2',
        'notebook',
    ],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='UBN-Checker',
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
    icon='ubn_checker\\resources\\ubn_checker.ico',
    version='version_info.txt',
)
