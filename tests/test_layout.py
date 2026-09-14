"""卡面版式：运行时坐标表、底图与固定文案。

``tools/`` 不参与打包（Nuitka 只带 assets、PyInstaller 只带 raw），
所以 ``card_layout`` 里照抄了一份 LAYOUT / THEMES；如果有 ``tools/``，
下面两个用例会加载 ``tools/make_card_templates.py`` 保证两份不会飘。
"""
import importlib.util
import os
import sys

import pytest

from chara_card import card_layout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS_SCRIPT = os.path.join(ROOT, 'tools', 'make_card_templates.py')

needs_tools = pytest.mark.skipif(
    not os.path.exists(TOOLS_SCRIPT),
    reason='缺少 tools/make_card_templates.py（本分支没有 tools/，坐标表以 card_layout 为准）',
)


def load_tools_module():
    """按文件路径加载 tools/make_card_templates.py（不写 __pycache__）"""
    spec = importlib.util.spec_from_file_location('make_card_templates', TOOLS_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


@needs_tools
def test_layout_matches_template_generator():
    assert card_layout.LAYOUT == load_tools_module().LAYOUT


@needs_tools
def test_themes_match_template_generator():
    assert card_layout.THEMES == load_tools_module().THEMES


def test_card_size_is_the_2x_canvas():
    assert (card_layout.CARD_W, card_layout.CARD_H) == (1200, 1676)
    assert card_layout.CARD_SIZE == (1200, 1676)


def test_card_types_point_at_existing_templates():
    from chara_card import chara_gui

    assert set(card_layout.CARD_TYPES) == {'chara', 'isekai'}
    assert card_layout.DEFAULT_CARD_TYPE in card_layout.CARD_TYPES
    for key, cfg in card_layout.CARD_TYPES.items():
        assert cfg['name'] in card_layout.CARD_TYPE_NAMES
        for side in ('front', 'back'):
            image = chara_gui.open_template(key, side)
            assert image.size == card_layout.CARD_SIZE, (key, side)


def test_portrait_area_is_inside_the_portrait_box():
    """立绘粘贴区必须落在 LAYOUT 的 portrait_box 里，并让出模板描边"""
    box = card_layout.PORTRAIT_BOX
    area = card_layout.PORTRAIT_AREA
    assert box[0] < area[0] < area[2] < box[2]
    assert box[1] < area[1] < area[3] < box[3]
    assert card_layout.PORTRAIT_INSET > 0
    width, height = card_layout.PORTRAIT_SIZE
    assert (width, height) == (area[2] - area[0], area[3] - area[1])
    # PORTRAIT_POS 是 (top, left)，与 change_background 的参数同序
    assert card_layout.PORTRAIT_POS == (area[1], area[0])
    assert card_layout.PORTRAIT_RADIUS > 0


def test_notice_text_is_the_new_disclaimer():
    assert card_layout.NOTICE_TEXT.startswith('本工具生成的一切卡片均为虚构设定')
    assert '现实中的任何证件无关' in card_layout.NOTICE_TEXT
    assert '法律法规' not in card_layout.NOTICE_TEXT


def test_field_labels_are_the_new_ones():
    labels = [row['label'] for row in card_layout.LAYOUT['rows']]
    assert labels == ['种族', '性别', '诞生历', '所属', '定居地']
    assert card_layout.CODE_LABEL == '角色编号'
    assert list(card_layout.FOOTER_LABELS) == ['制作·社团', '企划期间']
    assert list(card_layout.LAYOUT['back_texts']) == ['org', 'life', 'mobile']
    assert card_layout.LAYOUT['back_texts']['mobile']['label'] == '联络印记'
