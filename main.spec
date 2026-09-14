# -*- mode: python ; coding: utf-8 -*-

# 已按 PyInstaller 6.x 现代化：
#   - 移除 Analysis 的 win_no_prefer_redirects / win_private_assemblies（6.x 已删除这两个参数）
#   - 移除 cipher / block_cipher（6.x 已移除字节码加密）
#   - COLLECT 不再传 a.zipfiles（已废弃）
#
# 本 spec 用于 onedir 打包（macOS 打包 .app 用；Windows 一键打包见 build-windows.bat）

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[('raw', 'raw')],
    hiddenimports=[],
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
    name='main',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['raw/img/logo.icns'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='main',
)
