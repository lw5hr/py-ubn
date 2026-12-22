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

# One folder (onedir) instead of one file: a one-file exe unpacks itself to a
# temp folder at every start, which antivirus heuristics often flag.
# UPX is off for the same reason.
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='UBN-Checker',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='ubn_checker\\resources\\ubn_checker.ico',
    version='version_info.txt',
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='UBN-Checker',
)
