"""卡面合成流程的端到端测试（不打开界面窗口）。

本仓库（pyinstaller 分支）资源在 ``raw/`` 下，没有 ``face_opencv``，
因此抠人脸相关用例只在 nuitka 分支存在。
"""
import os

import cv2
import numpy as np
import pytest
from PIL import Image

from chara_card import card_layout, chara_data, chara_gui

CARD_SIZE = (1200, 1676)  # 二次元卡面底图尺寸（不再是 A4 2480 × 3508）
PORTRAIT_TOP, PORTRAIT_LEFT = chara_gui.PORTRAIT_POS


def front_template(card_type='chara'):
    return chara_gui.open_template(card_type, 'front')


def back_template(card_type='chara'):
    return chara_gui.open_template(card_type, 'back')


def test_assets_are_resolvable():
    for card_type in card_layout.CARD_TYPES:
        assert front_template(card_type).size == CARD_SIZE, card_type
        assert back_template(card_type).size == CARD_SIZE, card_type
    for font in ('hei.ttf', 'fzhei.ttf', 'ocrb10bt.ttf'):
        assert os.path.exists(os.path.join(chara_data.RAW_DIR, 'fonts', font)), font


@pytest.mark.parametrize('fixture_name', ['rgb_avatar', 'rgba_avatar'])
@pytest.mark.parametrize('card_type', ['chara', 'isekai'])
def test_build_card_auto_background(request, fixture_name, card_type, card_info):
    """三通道/四通道立绘、两种卡面都要能走通自动抠图"""
    avatar = request.getfixturevalue(fixture_name)
    images, tips = chara_gui.build_card(card_type, card_info, avatar, auto_bg=True)
    assert set(images) == {'front_color', 'front_bw', 'back_color', 'back_bw'}
    for image in images.values():
        assert image.size == CARD_SIZE
    assert images['front_bw'].mode == 'L'
    assert images['back_bw'].mode == 'L'
    assert tips == []


def test_build_card_plain_paste(rgb_avatar, card_info):
    images, _ = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=False)
    for image in images.values():
        assert image.size == CARD_SIZE
    assert images['front_bw'].mode == 'L'


def test_build_card_without_avatar(card_info):
    """不选立绘时也应该能出卡（只输出底图 + 文字）"""
    images, tips = chara_gui.build_card('chara', card_info)
    assert images['front_color'].size == CARD_SIZE
    assert tips == []


def test_unknown_card_type_raises(card_info):
    with pytest.raises(ValueError):
        chara_gui.build_card('no-such-card', card_info)


def test_change_background_matches_reference_loop(rgb_avatar):
    """向量化实现必须与原来的逐像素循环结果完全一致"""
    avatar_array = chara_gui.pil_to_cv_bgra(Image.open(rgb_avatar))
    background = chara_gui.pil_to_cv_bgra(front_template())

    resized = cv2.resize(avatar_array, chara_gui.PORTRAIT_SIZE)
    hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
    base = hsv[0, 0]
    mask = cv2.inRange(hsv, np.array(base - [5, 30, 30]), np.array(base + [5, 30, 30]))
    dilate = cv2.dilate(cv2.erode(mask, None, iterations=1), None, iterations=1)

    reference = background.copy()
    for i in range(resized.shape[0]):
        for j in range(resized.shape[1]):
            if dilate[i, j] == 0:
                reference[PORTRAIT_TOP + i, PORTRAIT_LEFT + j] = resized[i, j]

    actual = chara_gui.change_background(
        resized.copy(), background.copy(), chara_gui.PORTRAIT_SIZE, chara_gui.PORTRAIT_POS
    )
    assert np.array_equal(reference, actual)


def test_change_background_out_of_bounds_does_not_raise(rgb_avatar):
    background = chara_gui.pil_to_cv_bgra(front_template())
    avatar_array = chara_gui.pil_to_cv_bgra(Image.open(rgb_avatar))
    result = chara_gui.change_background(
        avatar_array, background, chara_gui.PORTRAIT_SIZE, (1600, 1100)
    )
    assert result.shape == background.shape


def test_portrait_window_keeps_template_frame(rgb_avatar, card_info):
    """立绘贴上去以后，模板的立绘窗描边不能被方角立绘糊掉"""
    images, _ = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=True)
    drawn = np.asarray(images['front_color'].convert('RGB'))
    template = np.asarray(front_template())
    box = card_layout.PORTRAIT_BOX
    corner = template[box[1]:box[1] + 4, box[0]:box[0] + 40]
    assert np.array_equal(drawn[box[1]:box[1] + 4, box[0]:box[0] + 40], corner)


def test_text_and_avatar_are_drawn(rgb_avatar, card_info):
    """改角色编号只影响编号区域；立绘区域必须被内容覆盖"""
    base = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=True)[0]['front_color']
    other_info = dict(card_info, code='110101104207194444')
    other = chara_gui.build_card('chara', other_info, rgb_avatar, auto_bg=True)[0]['front_color']

    base_array = np.asarray(base.convert('RGB'))
    other_array = np.asarray(other.convert('RGB'))
    assert not np.array_equal(base_array, other_array)

    template = np.asarray(front_template())
    avatar_region = base_array[PORTRAIT_TOP:PORTRAIT_TOP + 200, PORTRAIT_LEFT:PORTRAIT_LEFT + 200]
    template_region = template[PORTRAIT_TOP:PORTRAIT_TOP + 200, PORTRAIT_LEFT:PORTRAIT_LEFT + 200]
    assert not np.array_equal(avatar_region, template_region)


@pytest.mark.parametrize('card_type', ['chara', 'isekai'])
def test_front_and_back_text_are_drawn(card_type, card_info):
    """正面与背面都必须与底图不同（说明文字真的画上去了）"""
    images, _ = chara_gui.build_card(card_type, card_info)
    assert not np.array_equal(
        np.asarray(images['front_color']), np.asarray(front_template(card_type))
    )
    assert not np.array_equal(
        np.asarray(images['back_color']), np.asarray(back_template(card_type))
    )


def test_each_layout_anchor_actually_changes_pixels(card_info):
    """逐块检查版式锚点：角色名 / 5 行 / 角色编号 / 页脚 / 底部小字 / 卡背三行"""
    images, _ = chara_gui.build_card('chara', card_info)
    drawn_front = np.asarray(images['front_color'].convert('RGB')).astype(int)
    drawn_back = np.asarray(images['back_color'].convert('RGB')).astype(int)
    template_front = np.asarray(front_template()).astype(int)
    template_back = np.asarray(back_template()).astype(int)

    layout = card_layout.LAYOUT
    blocks = {
        '角色名': (layout['name_pos'], layout['name_size'] * 4, layout['name_size']),
        '原点罗马字': (layout['roman_pos'], 220, layout['roman_size']),
        '角色编号': (layout['code_pos'], layout['code_band'][2] - layout['code_pos'][0] - 12,
                 layout['code_size']),
        '编号小标签': (layout['code_label_pos'], 90, layout['code_label_size']),
        '底部小字': ((layout['notice_center'][0] - 400, layout['notice_center'][1] - 14), 800, 30),
    }
    for row in layout['rows']:
        blocks['行-' + row['key']] = ((row['value_pos'][0], row['value_pos'][1] - 34),
                                     row.get('wrap') or 300, row['size'])
    for index, box in enumerate(layout['footer_boxes']):
        blocks['页脚%d' % index] = ((box[0] + 18, box[1] + 12), box[2] - box[0] - 30, 60)

    for name, ((x, y), width, height) in blocks.items():
        region_drawn = drawn_front[y:y + height, x:x + width]
        region_template = template_front[y:y + height, x:x + width]
        assert region_drawn.shape == region_template.shape and region_drawn.size > 0, name
        assert not np.array_equal(region_drawn, region_template), '卡面文字未画上：%s' % name

    for key, cfg in layout['back_texts'].items():
        x, y = cfg['label_pos']
        box = (slice(y - 44, y + cfg['size'] + 8), slice(x, layout['back_plate'][2] - 48))
        assert not np.array_equal(drawn_back[box], template_back[box]), '卡背文字未画上：%s' % key


def test_output_names_are_front_and_back():
    """输出从一张 A4 变成 卡面/卡背 × 彩色/黑白 共 4 个文件"""
    assert chara_gui.output_names('chara') == {
        'front_color': 'front-color.png',
        'front_bw': 'front-bw.png',
        'back_color': 'back-color.png',
        'back_bw': 'back-bw.png',
    }
    assert chara_gui.output_names('isekai')['back_bw'] == 'isekai-back-bw.png'
    assert chara_gui.FRONT_COLOR_IMAGE_NAME == 'front-color.png'
    assert chara_gui.FRONT_BW_IMAGE_NAME == 'front-bw.png'
    assert chara_gui.BACK_COLOR_IMAGE_NAME == 'back-color.png'
    assert chara_gui.BACK_BW_IMAGE_NAME == 'back-bw.png'


def test_card_type_lookup_by_chinese_name():
    assert chara_gui.card_type_by_name('角色设定卡') == 'chara'
    assert chara_gui.card_type_by_name('异世界来客证') == 'isekai'
    assert chara_gui.card_type_by_name('不认识的名字') == card_layout.DEFAULT_CARD_TYPE


def test_gui_wording_has_no_real_id_card_fields():
    """界面上的字段名与窗口标题都要换成二次元口径（直接读源码，不弹窗）"""
    import inspect
    import re

    source = inspect.getsource(chara_gui.CardGen.show_ui)
    labels = set(re.findall(r"text='([^']*)'", source))
    for banned in ('姓名:', '民族:', '住址:', '证件号码:', '签发机关:', '有效期限:', '出生年:'):
        assert banned not in labels, banned
    for required in ('角色名:', '性别:', '种族:', '诞生年:', '定居地:', '角色编号:', '所属:', '企划期间:'):
        assert required in labels, required

    # 窗口标题由 card_layout.WINDOW_TITLE 提供（含发布序列 Q1/Q2…）
    assert 'root.title(card_layout.WINDOW_TITLE)' in source
    assert card_layout.WINDOW_TITLE.startswith('角色设定卡生成器')
    assert '身份证' not in source


def test_normalize_info_fills_derived_fields():
    """诞生历、原点罗马字、联络印记都能由少量字段推出来"""
    info = chara_gui.normalize_info({'name': '白鹭洲', 'year': '1042', 'month': '7', 'day': '19',
                                     'origin': '艾尔尼亚'})
    assert info['birth'] == '星历 1042.07.19'
    assert info['roman'] == 'ERNIA · ERN'
    assert info['mobile'].split(' ')[0] in chara_data.CONTACT_PREFIXES


def test_wrap_text_adds_ellipsis_when_too_long():
    """定居地一行放不下时折行，超过两行则截断加省略号"""
    font = chara_gui.load_font(40)
    lines = chara_gui.wrap_text('月读区 · 银铃町 7 · 望月大街 12 号第三层', font, 364, max_lines=2)
    assert len(lines) == 2
    assert lines[-1].endswith('…')
    assert all(font.getlength(line) <= 364 for line in lines)


def test_fit_font_shrinks_long_text():
    """页脚“企划期间”这类长文本会自动缩字号，不越出版面"""
    text = '2016.09.11-2036.09.11'
    big = chara_gui.load_font(32)
    assert big.getlength(text) > 258  # 32px 下确实放不下
    fitted = chara_gui.fit_font(text, 258, 32)
    assert fitted.getlength(text) <= 258
    assert fitted.size < 32


def test_pil_to_cv_bgra_equals_implicit_conversion(rgb_avatar):
    """显式转换与原先直接交给 OpenCV 的隐式转换结果一致"""
    implicit = cv2.cvtColor(np.asarray(Image.open(rgb_avatar)), cv2.COLOR_RGBA2BGRA)
    explicit = chara_gui.pil_to_cv_bgra(Image.open(rgb_avatar))
    assert np.array_equal(implicit, explicit)
