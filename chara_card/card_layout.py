"""卡面版式与配色（角色设定卡 / 异世界来客证）。

卡面底图 ``assets/img/card/{chara,isekai}-{front,back}.png``（1200 × 1676）由
``tools/make_card_templates.py`` 生成：那里只画“框 / 底色 / 装饰 / 行标签”，
文字与立绘由本包在运行时按同一张坐标表绘制。

``tools/`` 不参与打包（Nuitka 只带 ``assets``，PyInstaller 只带 ``raw``），
运行时不能 import 它，因此这里把那张表照抄一份。为了保证两边不会飘，
``tests/test_layout.py`` 会用 importlib 直接加载 ``tools/make_card_templates.py``
并逐项比对两份 ``LAYOUT`` / ``THEMES``。

坐标均为 1200 × 1676 的 2 倍图坐标；Tauri 端 canvas 为 600 × 838，绘制时统一 × 0.5。
"""
CARD_W, CARD_H = 1200, 1676
CARD_SIZE = (CARD_W, CARD_H)

# ---------------------------------------------------------------- 版式坐标
# 与 tools/make_card_templates.py 的 LAYOUT 完全一致（有测试逐项比对）
LAYOUT = {
    'frame_inset': 26,
    'title_center': (646, 108),
    'title_size': 52,
    'subtitle_center': (646, 162),
    'subtitle_size': 22,
    'emblem_center': (112, 126),
    'emblem_radius': 46,
    'divider_y': 196,
    # 正面：右侧立绘窗
    'portrait_box': (700, 232, 1144, 1204),
    'portrait_radius': 22,
    # 正面：左列文字锚点（左对齐）
    'name_pos': (76, 344),
    'name_size': 72,
    'roman_pos': (78, 414),
    'roman_size': 30,
    'rows': [
        {'key': 'race', 'label': '种族', 'label_pos': (76, 520), 'value_pos': (272, 520), 'size': 42},
        {'key': 'sex', 'label': '性别', 'label_pos': (76, 606), 'value_pos': (272, 606), 'size': 42},
        {'key': 'birth', 'label': '诞生历', 'label_pos': (76, 692), 'value_pos': (272, 692), 'size': 42},
        {'key': 'org', 'label': '所属', 'label_pos': (76, 778), 'value_pos': (272, 778), 'size': 42},
        {'key': 'addr', 'label': '定居地', 'label_pos': (76, 864), 'value_pos': (272, 864), 'size': 40, 'wrap': 364},
    ],
    # 正面：角色编号条
    'code_band': (60, 1000, 656, 1180),
    'code_label_pos': (96, 1042),
    'code_label_size': 28,
    'code_pos': (96, 1116),
    'code_size': 46,
    # 正面：页脚双板（制作·社团 / 企划期间）
    'footer_boxes': [(60, 1436, 354, 1560), (372, 1436, 666, 1560)],
    'footer_label_size': 26,
    'footer_value_size': 32,
    'notice_center': (600, 1618),
    'notice_size': 22,
    # 背面：居中徽记 + 说明
    'back_emblem_center': (600, 470),
    'back_emblem_radius': 150,
    'back_plate': (150, 700, 1050, 1160),
    'back_plate_radius': 18,
    'back_texts': {
        'org': {'label': '制作·社团', 'label_pos': (206, 786), 'value_pos': (206, 852), 'size': 52},
        'life': {'label': '企划期间', 'label_pos': (206, 946), 'value_pos': (206, 1012), 'size': 44},
        'mobile': {'label': '联络印记', 'label_pos': (206, 1096), 'value_pos': (206, 1152), 'size': 40},
    },
}

# ---------------------------------------------------------------- 配色（与模板一致）
# 文字用色必须和底图同一套主题，否则会出现“亮底亮字”
THEMES = {
    # 角色设定卡：深靛 + 金 + 青
    'chara': {
        'name': '角色设定卡',
        'subtitle': 'CHARACTER SHEET',
        'bg_top': (26, 20, 54),
        'bg_mid': (48, 30, 88),
        'bg_bottom': (12, 10, 26),
        'frame': (232, 196, 110),
        'frame_soft': (150, 124, 70),
        'accent': (126, 216, 255),
        'plate': (30, 24, 62),
        'text': (240, 238, 250),
        'text_dim': (176, 170, 205),
        'glow': (92, 72, 190),
    },
    # 异世界来客证：深青 + 铜 + 薄荷
    'isekai': {
        'name': '异世界来客证',
        'subtitle': 'ISEKAI VISITOR PASS',
        'bg_top': (8, 34, 44),
        'bg_mid': (14, 66, 68),
        'bg_bottom': (5, 20, 26),
        'frame': (224, 168, 102),
        'frame_soft': (140, 104, 62),
        'accent': (140, 240, 208),
        'plate': (10, 44, 52),
        'text': (238, 246, 244),
        'text_dim': (166, 196, 194),
        'glow': (40, 140, 130),
    },
}

DEFAULT_CARD_TYPE = 'chara'

# 正面标题 / 副标题由模板烤在底图上，这里只记录种类名与文件位置
CARD_TYPES = {
    'chara': {
        'name': '角色设定卡',
        'front': 'img/card/chara-front.png',
        'back': 'img/card/chara-back.png',
    },
    'isekai': {
        'name': '异世界来客证',
        'front': 'img/card/isekai-front.png',
        'back': 'img/card/isekai-back.png',
    },
}

CARD_TYPE_NAMES = [CARD_TYPES[key]['name'] for key in CARD_TYPES]

# ---------------------------------------------------------------- 派生几何
_INSET = LAYOUT['frame_inset']

# 立绘窗：外框（含模板描边）
PORTRAIT_BOX = LAYOUT['portrait_box']
# 立绘窗描边宽度 = 外框 4px + 内圈 2px（见 make_card_templates.build_front），
# 让出 12px 才能保住模板的金框与青色内圈，不让方角立绘把它们糊掉
PORTRAIT_INSET = 12
PORTRAIT_AREA = (
    PORTRAIT_BOX[0] + PORTRAIT_INSET,
    PORTRAIT_BOX[1] + PORTRAIT_INSET,
    PORTRAIT_BOX[2] - PORTRAIT_INSET,
    PORTRAIT_BOX[3] - PORTRAIT_INSET,
)
# 立绘缩放后的尺寸 (宽, 高)
PORTRAIT_SIZE = (PORTRAIT_AREA[2] - PORTRAIT_AREA[0], PORTRAIT_AREA[3] - PORTRAIT_AREA[1])
# 立绘粘贴位置 (top, left)，与 change_background 的 center 参数同序
PORTRAIT_POS = (PORTRAIT_AREA[1], PORTRAIT_AREA[0])
# 圆角半径：比内圈半径略大，用来把方角立绘的四角还原成模板
PORTRAIT_RADIUS = LAYOUT['portrait_radius'] - 6

# 左列行的取值区右边界（模板里那条虚线画到 x=656）
ROW_VALUE_RIGHT = 656

# ---------------------------------------------------------------- 固定文案
# 正面编号条上的小标签
CODE_LABEL = '角色编号'
# 正面页脚两块板的标题（与背面 back_texts 的标题共用一份，保证口径一致）
FOOTER_LABELS = (LAYOUT['back_texts']['org']['label'], LAYOUT['back_texts']['life']['label'])
# 背面三行标题的字号（与 tools 的预览一致，未进 LAYOUT）
BACK_LABEL_SIZE = 30

# 底部小字免责说明（替换原来的“仅做研究使用，请遵守当地法律法规”）
# 发布序列（Q1、Q2…）：改名/发版时只改这里
RELEASE_LABEL = 'Q1'

NOTICE_TEXT = '本工具生成的一切卡片均为虚构设定，仅用于同人创作、跑团与角色扮演，与现实中的任何证件无关'
WINDOW_TITLE = '角色设定卡生成器 · %s' % RELEASE_LABEL

# 字体（都在 assets/fonts 或 raw/fonts 下）
FONT_MAIN = 'hei.ttf'
FONT_BIRTH = 'fzhei.ttf'
FONT_MONO = 'ocrb10bt.ttf'
