import os
import sys


def get_assets_path(relative_path):
    """获取资源的绝对路径，无论是在开发环境还是在打包后的环境中。"""
    base_path = get_base_path()
    return os.path.join(base_path, "assets", relative_path)


def get_resource_path(relative_path):
    """获取资源的绝对路径，无论是在开发环境还是在打包后的环境中。"""
    base_path = get_base_path()
    return os.path.join(base_path, relative_path)


def get_base_path():
    if hasattr(os, '__builtins__'):
        if '__nuitka_binary_dir' in os.__builtins__:
            return os.__builtins__['__nuitka_binary_dir']

    # 打包后，资源文件会被放在 sys._MEIPASS 目录下
    if hasattr(sys, '_MEIPASS'):
        # 单个exe解药后的路径
        base_path = sys._MEIPASS
    else:
        # 开发环境下，资源文件相对于本文件所在的仓库根目录，
        # 不要用 os.path.abspath('.')：那样只有恰好 cd 到仓库根目录才能跑起来
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return base_path
