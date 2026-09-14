"""测试公共夹具与工具。"""
import os
import sys

import pytest
from PIL import Image

# 保证可以直接 import 仓库内的包（pytest 的 pythonpath 配置之外的兜底）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def make_avatar(path, size=(320, 400), mode='RGB'):
    """生成一张“纯色背景 + 人形色块”的测试立绘。

    左上角像素会被自动抠图当作背景色，因此这里用纯色背景。
    """
    background = (60, 120, 200)
    image = Image.new('RGB', size, background)
    pixels = image.load()
    for y in range(int(size[1] * 0.2), int(size[1] * 0.9)):
        for x in range(int(size[0] * 0.3), int(size[0] * 0.7)):
            pixels[x, y] = (235, 200, 180)
    if mode == 'RGBA':
        image = image.convert('RGBA')
    image.save(path)
    return path


@pytest.fixture
def rgb_avatar(tmp_path):
    """三通道 jpg 立绘（没有 alpha 通道）"""
    return make_avatar(str(tmp_path / 'avatar.jpg'), mode='RGB')


@pytest.fixture
def rgba_avatar(tmp_path):
    """四通道 png 立绘"""
    return make_avatar(str(tmp_path / 'avatar.png'), mode='RGBA')


@pytest.fixture
def card_info():
    """一张卡的完整虚构设定（角色编号末位 3 是按加权重 11 算出来的校验位）"""
    return {
        'name': '白鹭洲',
        'sex': '女',
        'race': '精灵',
        'birth': '星历 1042.07.19',
        'addr': '月读区 · 银铃町 7',
        'code': '110101104207193043',
        'org': '星见学园 美术部',
        'life': '2016.09.11-2036.09.11',
        'origin': '艾尔尼亚',
        'mobile': '星语 4821-0937',
    }
