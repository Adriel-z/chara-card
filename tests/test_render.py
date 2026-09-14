"""卡面合成流程的端到端测试（不打开界面窗口）。"""
import os

import cv2
import numpy as np
import pytest
from PIL import Image

from chara_card import card_layout, chara_data, chara_gui, face_opencv
from utils import res_util

CARD_SIZE = (1200, 1676)  # 二次元卡面底图尺寸（不再是 A4 2480 × 3508）
PORTRAIT_TOP, PORTRAIT_LEFT = chara_gui.PORTRAIT_POS


def front_template(card_type='chara'):
    return Image.open(res_util.get_assets_path(card_layout.CARD_TYPES[card_type]['front'])).convert('RGB')


def back_template(card_type='chara'):
    return Image.open(res_util.get_assets_path(card_layout.CARD_TYPES[card_type]['back'])).convert('RGB')


def test_assets_are_resolvable():
    for card_type in card_layout.CARD_TYPES:
        assert front_template(card_type).size == CARD_SIZE, card_type
        assert back_template(card_type).size == CARD_SIZE, card_type
    for font in ('hei.ttf', 'fzhei.ttf', 'ocrb10bt.ttf'):
        assert os.path.exists(res_util.get_assets_path('fonts/' + font)), font


@pytest.mark.parametrize('fixture_name', ['rgb_avatar', 'rgba_avatar'])
@pytest.mark.parametrize('card_type', ['chara', 'isekai'])
def test_build_card_auto_background(request, fixture_name, card_type, card_info):
    """三通道/四通道立绘、两种卡面都要能走通自动抠图"""
    avatar = request.getfixturevalue(fixture_name)
    images, tips = chara_gui.build_card(card_type, card_info, avatar, auto_bg=True, crop_face=False)
    assert set(images) == {'front_color', 'front_bw', 'back_color', 'back_bw'}
    for image in images.values():
        assert image.size == CARD_SIZE
    assert images['front_bw'].mode == 'L'
    assert images['back_bw'].mode == 'L'
    assert tips == []


def test_build_card_plain_paste(rgb_avatar, card_info):
    images, _ = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=False, crop_face=False)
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


def test_face_crop_failure_falls_back_to_original(rgb_avatar, card_info, tmp_path, monkeypatch):
    """未检测到人脸时必须回退原图，不能去读上一次残留的 out-face.png"""
    monkeypatch.chdir(tmp_path)
    stale = tmp_path / chara_gui.FACE_IMAGE_NAME
    Image.new('RGB', (50, 50), (255, 0, 0)).save(stale)

    images, tips = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=True, crop_face=True)
    assert images['front_color'].size == CARD_SIZE
    assert len(tips) == 1
    # 旧文件没有被当成这一次的人脸结果（立绘区不应是纯红）
    region = np.asarray(images['front_color'].convert('RGB'))[
        PORTRAIT_TOP + 100:PORTRAIT_TOP + 150, PORTRAIT_LEFT + 100:PORTRAIT_LEFT + 150
    ]
    assert not np.all(region == np.array([255, 0, 0]))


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
    images, _ = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=True, crop_face=False)
    drawn = np.asarray(images['front_color'].convert('RGB'))
    template = np.asarray(front_template())
    box = card_layout.PORTRAIT_BOX
    # 外框左上角那一小段金线必须和模板一致
    corner = template[box[1]:box[1] + 4, box[0]:box[0] + 40]
    assert np.array_equal(drawn[box[1]:box[1] + 4, box[0]:box[0] + 40], corner)


def test_text_and_avatar_are_drawn(rgb_avatar, card_info):
    """改角色编号只影响编号区域；立绘区域必须被内容覆盖"""
    base = chara_gui.build_card('chara', card_info, rgb_avatar, auto_bg=True, crop_face=False)[0]['front_color']
    other_info = dict(card_info, code='110101104207194444')
    other = chara_gui.build_card('chara', other_info, rgb_avatar, auto_bg=True, crop_face=False)[0]['front_color']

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
        '序号/原点': (layout['roman_pos'], 220, layout['roman_size']),
        '角色编号': (layout['code_pos'], 340, layout['code_size']),
        '编号标签': (layout['code_label_pos'], 90, layout['code_label_size']),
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
        box = (slice(y - 44, y + cfg['size'] + 8), slice(x, card_layout.LAYOUT['back_plate'][2] - 48))
        assert not np.array_equal(drawn_back[box], template_back[box]), '卡背文字未画上：%s' % key


def test_output_names_are_front_and_back():
    """输出从一张 A4 变成 卡面/卡背 × 彩色/黑白 共 4 个文件"""
    assert chara_gui.output_names('chara') == {
        'front_color': 'chara-front-color.png',
        'front_bw': 'chara-front-bw.png',
        'back_color': 'chara-back-color.png',
        'back_bw': 'chara-back-bw.png',
    }
    assert chara_gui.output_names('isekai')['back_bw'] == 'isekai-back-bw.png'
    assert chara_gui.FRONT_COLOR_IMAGE_NAME == 'chara-front-color.png'
    assert chara_gui.FRONT_BW_IMAGE_NAME == 'chara-front-bw.png'
    assert chara_gui.BACK_COLOR_IMAGE_NAME == 'chara-back-color.png'
    assert chara_gui.BACK_BW_IMAGE_NAME == 'chara-back-bw.png'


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


def test_face_model_is_bundled():
    """人脸检测模型随项目分发，不能依赖 OpenCV 的 cv2/data 目录"""
    model_path = face_opencv.get_face_model_path()
    assert os.path.exists(model_path), '缺少 %s，请从 opencv_zoo 获取该模型' % model_path
    assert os.path.getsize(model_path) > 100 * 1024, '模型文件看起来是 LFS 指针而不是真模型'
    # 能真正创建出检测器
    assert face_opencv.create_face_detector(100, 100) is not None


def test_crop_face_returns_false_when_no_face(rgb_avatar, tmp_path):
    output = tmp_path / 'face.png'
    assert face_opencv.crop_face_opencv(rgb_avatar, str(output)) is False
    assert not output.exists()


def test_detect_face_box_returns_none_without_face(rgb_avatar):
    assert face_opencv.detect_face_box(cv2.imread(rgb_avatar)) is None


# 可选：把任意真实人脸照片放到 tests/data/face_sample.jpg 后，这个用例会自动生效
FACE_SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'face_sample.jpg')


@pytest.mark.skipif(not os.path.exists(FACE_SAMPLE), reason='需要 tests/data/face_sample.jpg（真实人脸照片）')
def test_crop_face_succeeds_on_real_face(tmp_path):
    output = tmp_path / 'face.jpg'
    assert face_opencv.crop_face_opencv(FACE_SAMPLE, str(output)) is True
    assert output.exists()
    assert Image.open(output).size[0] > 0
