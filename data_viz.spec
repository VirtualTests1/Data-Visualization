# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller Spec File for Modern Data Visualization App

Usage:
    # Windows
    pyinstaller data_viz.spec --clean
    
    # MacOS
    pyinstaller data_viz.spec --clean --windowed
    
    # Linux
    pyinstaller data_viz.spec --clean
"""

import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT, BUNDLE

# 应用名称
APP_NAME = "DataVisualizationApp"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Modern Data Visualization Application"

# 主脚本路径
main_script = os.path.join(os.path.dirname(os.path.abspath(SPEC)), 'calc.py')

# 收集隐藏导入
hiddenimports = [
    'customtkinter',
    'matplotlib',
    'matplotlib.pyplot',
    'matplotlib.backends',
    'matplotlib.backends.backend_tkagg',
    'matplotlib.backend_bases',
    'pandas',
    'numpy',
    'sklearn',
    'sklearn.linear_model',
    'sklearn.cluster',
    'tkinter',
    'tkinter.filedialog',
    'tkinter.messagebox',
    'ctypes',
    'json',
    'pickle',
    'datetime',
    'threading',
    'random',
    'time',
    'os',
    'sys',
    'io',
]

# 尝试添加可选依赖
try:
    import openpyxl
    hiddenimports.append('openpyxl')
except ImportError:
    pass

try:
    import xlrd
    hiddenimports.append('xlrd')
except ImportError:
    pass

try:
    import PIL
    hiddenimports.append('PIL')
    hiddenimports.append('PIL.Image')
    hiddenimports.append('PIL.TiffImagePlugin')
except ImportError:
    pass

# 收集数据文件
datas = []

# 添加 matplotlib 数据文件
matplotlib_datas = collect_data_files('matplotlib')
datas.extend(matplotlib_datas)

# 添加 customtkinter 数据文件
try:
    customtkinter_datas = collect_data_files('customtkinter')
    datas.extend(customtkinter_datas)
except Exception:
    pass

# 收集所有子模块
all_submodules = []
for module in ['matplotlib', 'pandas', 'numpy', 'sklearn', 'customtkinter']:
    try:
        submodules = collect_submodules(module)
        all_submodules.extend(submodules)
    except Exception:
        pass

hiddenimports.extend(all_submodules)

# 分析
a = Analysis(
    [main_script],
    pathex=[],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib.tests',
        'pandas.tests',
        'numpy.tests',
        'sklearn.tests',
        'test',
        'tests',
        'unittest',
        'pytest',
        'tkinter.test',
        'ctypes.test',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=None,
    noarchive=False,
)

# 创建 PYZ
pyz = PYZ(a.pure, a.zipped_data, cipher=None)

# 平台特定配置
if sys.platform == 'win32':
    # Windows 配置
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,  # 不显示控制台窗口
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=None,  # 可以添加 .ico 图标文件路径
    )
    
elif sys.platform == 'darwin':
    # MacOS 配置
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=APP_NAME,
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
    )
    
    # 创建应用 bundle
    coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name=APP_NAME,
    )
    
    # 创建 DMG 包
    app = BUNDLE(
        coll,
        name=f'{APP_NAME}.app',
        icon=None,  # 可以添加 .icns 图标文件路径
        bundle_identifier='com.datavisualization.app',
        info_plist={
            'CFBundleName': APP_NAME,
            'CFBundleDisplayName': APP_NAME,
            'CFBundleVersion': APP_VERSION,
            'CFBundleShortVersionString': APP_VERSION,
            'NSHighResolutionCapable': True,
            'NSRequiresAquaSystemAppearance': False,
            'LSMinimumSystemVersion': '10.15',
        },
    )

else:
    # Linux 配置
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name=APP_NAME,
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=True,  # Linux 下显示控制台以便调试
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
    )
