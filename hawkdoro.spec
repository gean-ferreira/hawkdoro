# -*- mode: python ; coding: utf-8 -*-
import os

block_cipher = None

a = Analysis(
    ['src/main.py'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('assets/icon.png', 'assets'),
        ('assets/icon.ico', 'assets'),
    ],
    hiddenimports=[
        'pynput.keyboard._win32',
        'pynput.mouse._win32',
        'pynput.keyboard._darwin',
        'pynput.mouse._darwin',
        'pynput.keyboard._xorg',
        'pynput.mouse._xorg',
        'pystray._win32',
        'pystray._darwin',
        'pystray._xorg',
        'platformdirs.windows',
        'platformdirs.macos',
        'platformdirs.unix',
    ],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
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
    name='hawkdoro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,          # Disabled to avoid antivirus false positives
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,      # No console window in release build
    icon='assets/icon.ico',
)
