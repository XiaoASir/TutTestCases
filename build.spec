# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 打包配置
用法: pyinstaller build.spec --clean --noconfirm
"""

import os

block_cipher = None
base_dir = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['launcher.py'],
    pathex=[base_dir],
    binaries=[],
    datas=[
        (os.path.join(base_dir, 'static'), 'static'),
        (os.path.join(base_dir, 'templates'), 'templates'),
        (os.path.join(base_dir, 'config.py'), '.'),
        (os.path.join(base_dir, 'services'), 'services'),
        (os.path.join(base_dir, 'app.py'), '.'),
    ],
    hiddenimports=[
        'flask',
        'flask_cors',
        'requests',
        'docx',
        'PyPDF2',
        'openpyxl',
        'services',
        'services.document_parser',
        'services.mimo_client',
        'services.xmind_generator',
        'services.excel_generator',
        'config',
        'app',
        'json',
        'zipfile',
        'uuid',
        'shutil',
        'socket',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'tkinter', 'matplotlib', 'numpy', 'scipy', 'pandas',
        'PIL', 'cv2', 'torch', 'tensorflow',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='PRD测试用例生成器',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
