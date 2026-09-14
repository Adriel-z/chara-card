"""生成二次元风格卡片模板（正面/背面 × 角色设定卡/异世界来客证）。

设计要点
--------
* 尺寸：1200 × 1676（2 倍图，卡面比例 0.716，接近 TCG 卡牌 63×88mm）
  - Tauri 端 canvas 用 600 × 838，绘制时坐标与字号统一乘 0.5
  - Python 端直接按 1200 × 1676 输出
* 所有几何与配色集中在本文件顶部的常量里，改风格只需改这里后重跑
* 模板只画“框/底色/装饰”，文字与立绘由程序绘制，锚点见 LAYOUT.md

用法::

    python tools/make_card_templates.py                # 输出到 assets/img/card/
    python tools/make_card_templates.py --out D:\\other\\assets\\img\\card

依赖：pillow、numpy（见 pyproject 的 dependencies）
"""
import argparse
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CARD_W, CARD_H = 1200, 1676

# ---------------------------------------------------------------- 版式坐标（2 倍图）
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
    # 正面：左列文字锚点（左对齐基线）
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

# ---------------------------------------------------------------- 配色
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


def font(size, mono=False):
    """取字体：编号用 OCR-B，其它用黑体（都来自 assets/fonts）"""
    name = 'ocrb10bt.ttf' if mono else 'hei.ttf'
    path = os.path.join(ROOT, 'assets', 'fonts', name)
    if not os.path.exists(path):
        path = os.path.join(ROOT, 'raw', 'fonts', name)
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- 绘制基元
def vertical_gradient(size, top, mid, bottom):
    w, h = size
    y = np.linspace(0.0, 1.0, h)[:, None]
    # 三段：0-0.55 顶→中，0.55-1 中→底
    t1 = np.clip(y / 0.55, 0, 1)
    t2 = np.clip((y - 0.55) / 0.45, 0, 1)
    top_a = np.array(top, dtype=float)[None, :]
    mid_a = np.array(mid, dtype=float)[None, :]
    bottom_a = np.array(bottom, dtype=float)[None, :]
    top_half = top_a * (1 - t1) + mid_a * t1
    bottom_half = mid_a * (1 - t2) + bottom_a * t2
    col = np.where(y < 0.55, top_half, bottom_half)
    img = np.repeat(col[:, None, :], w, axis=1)
    return Image.fromarray(img.astype('uint8'), 'RGB')


def add_radial_glow(img, center, radius, color, strength=0.5):
    w, h = img.size
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt((xx - center[0]) ** 2 + (yy - center[1]) ** 2)
    mask = np.clip(1 - dist / radius, 0, 1) ** 2 * strength
    base = np.asarray(img, dtype=float)
    glow = np.array(color, dtype=float)[None, None, :]
    out = base * (1 - mask[:, :, None]) + (base + glow * 0.55) * mask[:, :, None]
    return Image.fromarray(np.clip(out, 0, 255).astype('uint8'), 'RGB')


def overlay_stars(img, rng, count=190, color=(255, 255, 255)):
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    for _ in range(count):
        x = rng.uniform(0, w)
        y = rng.uniform(0, h)
        r = rng.choice([1, 1, 1.5, 2, 2.5])
        a = int(rng.uniform(40, 170))
        d.ellipse([x - r, y - r, x + r, y + r], fill=color + (a,))
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def overlay_lattice(img, spacing=54, color=(255, 255, 255), alpha=12):
    """斜向菱形网格，做一点“魔法阵/星盘”的底纹"""
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    w, h = img.size
    for i in range(-h, w + h, spacing):
        d.line([(i, 0), (i + h, h)], fill=color + (alpha,), width=1)
        d.line([(i, h), (i + h, 0)], fill=color + (alpha,), width=1)
    return Image.alpha_composite(img.convert('RGBA'), layer).convert('RGB')


def draw_magic_circle(draw, center, radius, theme, alpha=70, rings=4):
    """同心环 + 刻度 + 小菱形，作为水印/徽记底座"""
    cx, cy = center
    col = tuple(list(theme['frame']) + [alpha])
    soft = tuple(list(theme['accent']) + [alpha // 2])
    for i in range(rings):
        r = radius * (1 - i * 0.16)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=col, width=2 if i < 2 else 1)
    for i in range(48):
        a = math.radians(i * 7.5)
        r1 = radius
        r2 = radius - (12 if i % 4 == 0 else 6)
        draw.line(
            [cx + r1 * math.cos(a), cy + r1 * math.sin(a), cx + r2 * math.cos(a), cy + r2 * math.sin(a)],
            fill=soft,
            width=2 if i % 4 == 0 else 1,
        )
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        r = radius * 0.55
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        draw.polygon([(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], outline=soft)


def draw_emblem(img, center, radius, theme, seed=7):
    """徽记：外环 + 内环 + 八角星 + 符文点"""
    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = center
    rng = random.Random(seed)
    frame = tuple(list(theme['frame']) + [235])
    accent = tuple(list(theme['accent']) + [220])
    plate = tuple(list(theme['plate']) + [225])
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius], fill=plate, outline=frame, width=4)
    d.ellipse([cx - radius + 9, cy - radius + 9, cx + radius - 9, cy + radius - 9], outline=accent, width=2)
    # 八角星
    pts = []
    for i in range(16):
        a = math.radians(i * 22.5 - 90)
        rr = radius * (0.62 if i % 2 == 0 else 0.24)
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=tuple(list(theme['frame']) + [230]), outline=accent)
    # 符文点
    for i in range(12):
        a = math.radians(i * 30)
        r = radius * 0.82
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=accent)
    return layer


def draw_frame(draw, theme, inset=26):
    w, h = CARD_W, CARD_H
    frame = theme['frame']
    soft = theme['frame_soft']
    draw.rectangle([inset, inset, w - inset, h - inset], outline=frame, width=4)
    draw.rectangle([inset + 8, inset + 8, w - inset - 8, h - inset - 8], outline=soft, width=1)
    # 四角装饰
    arm = 86
    t = 10
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        x0 = inset + 8 if sx > 0 else w - inset - 8
        y0 = inset + 8 if sy > 0 else h - inset - 8
        draw.polygon(
            [
                (x0, y0),
                (x0 + sx * arm, y0),
                (x0 + sx * arm, y0 + sy * t),
                (x0 + sx * t, y0 + sy * t),
                (x0 + sx * t, y0 + sy * arm),
                (x0, y0 + sy * arm),
            ],
            fill=theme['frame'],
        )
        # 角上的小菱形
        dx, dy = x0 + sx * 26, y0 + sy * 26
        draw.polygon([(dx, dy - 9), (dx + 9, dy), (dx, dy + 9), (dx - 9, dy)], outline=theme['accent'])


def draw_plate(draw, box, theme, radius=14, fill_alpha=228):
    left, top, right, bottom = box
    plate = tuple(list(theme['plate']) + [fill_alpha])
    draw.rounded_rectangle([left, top, right, bottom], radius=radius, fill=plate,
                           outline=tuple(list(theme['frame']) + [220]), width=3)
    draw.rounded_rectangle([left + 7, top + 7, right - 7, bottom - 7], radius=max(2, radius - 6),
                           outline=tuple(list(theme['frame_soft']) + [160]), width=1)


def draw_label_chip(draw, pos, text, fnt, theme):
    """行首标签：带竖条的小标签"""
    x, y = pos
    draw.rectangle([x, y - 30, x + 6, y + 10], fill=theme['frame'])
    draw.text((x + 18, y - 34), text, font=fnt, fill=theme['text_dim'])


def draw_dotted_value_line(draw, x0, y, x1, theme, alpha=90):
    d = 6
    col = tuple(list(theme['frame_soft']) + [alpha])
    while x0 < x1:
        draw.line([x0, y, min(x0 + 6, x1), y], fill=col, width=2)
        x0 += d + 6


def center_text(draw, xy, text, fnt, fill):
    left, top, right, bottom = draw.textbbox((0, 0), text, font=fnt)
    draw.text((xy[0] - (right - left) / 2 - left, xy[1] - (bottom - top) / 2 - top), text, font=fnt, fill=fill)


def build_front(theme_key, seed=11):
    theme = THEMES[theme_key]
    rng = random.Random(seed)
    img = vertical_gradient((CARD_W, CARD_H), theme['bg_top'], theme['bg_mid'], theme['bg_bottom'])
    img = add_radial_glow(img, (922, 700), 620, theme['glow'], 0.55)
    img = add_radial_glow(img, (300, 1250), 520, theme['glow'], 0.28)
    img = overlay_lattice(img, 56, (255, 255, 255), 10)
    img = overlay_stars(img, rng, 170)

    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    # 立绘窗（先铺一层深色，避免立绘未覆盖时露底）
    pb = LAYOUT['portrait_box']
    d.rounded_rectangle(pb, radius=LAYOUT['portrait_radius'],
                        fill=tuple(list(theme['plate']) + [235]),
                        outline=tuple(list(theme['frame']) + [235]), width=4)
    d.rounded_rectangle([pb[0] + 9, pb[1] + 9, pb[2] - 9, pb[3] - 9],
                        radius=LAYOUT['portrait_radius'] - 8,
                        outline=tuple(list(theme['accent']) + [190]), width=2)
    # 立绘窗四角刻线
    arm = 46
    for sx, sy, cx0, cy0 in ((1, 1, pb[0], pb[1]), (-1, 1, pb[2], pb[1]),
                             (1, -1, pb[0], pb[3]), (-1, -1, pb[2], pb[3])):
        d.line([cx0, cy0, cx0 + sx * arm, cy0], fill=tuple(list(theme['frame']) + [240]), width=5)
        d.line([cx0, cy0, cx0, cy0 + sy * arm], fill=tuple(list(theme['frame']) + [240]), width=5)

    draw_frame(d, theme, LAYOUT['frame_inset'])

    # 标题
    f_title = font(LAYOUT['title_size'])
    f_sub = font(LAYOUT['subtitle_size'])
    center_text(d, LAYOUT['title_center'], theme['name'], f_title, theme['text'])
    center_text(d, LAYOUT['subtitle_center'], theme['subtitle'], f_sub, theme['text_dim'])
    # 标题两侧装饰线
    ty = LAYOUT['title_center'][1]
    d.line([206, ty, 520, ty], fill=tuple(list(theme['frame']) + [200]), width=2)
    d.line([772, ty, 1086, ty], fill=tuple(list(theme['frame']) + [200]), width=2)
    for x in (196, 530, 762, 1096):
        d.polygon([(x, ty - 7), (x + 7, ty), (x, ty + 7), (x - 7, ty)], outline=theme['accent'])
    # 分隔线
    dy = LAYOUT['divider_y']
    d.line([60, dy, 1140, dy], fill=tuple(list(theme['frame_soft']) + [170]), width=2)

    # 左列标签底纹 + 行分隔虚线
    for row in LAYOUT['rows']:
        lx, ly = row['label_pos']
        draw_label_chip(d, (lx, ly), row['label'], font(26), theme)
        draw_dotted_value_line(d, lx, ly + 22, 656, theme)

    # 编号条
    band = LAYOUT['code_band']
    draw_plate(d, band, theme, radius=16)
    d.line([band[0] + 12, band[1] + 62, band[2] - 12, band[1] + 62],
           fill=tuple(list(theme['frame_soft']) + [150]), width=1)

    # 页脚双板
    for box in LAYOUT['footer_boxes']:
        draw_plate(d, box, theme, radius=12, fill_alpha=210)
        d.line([box[0] + 14, box[1] + 46, box[2] - 14, box[1] + 46],
               fill=tuple(list(theme['frame_soft']) + [130]), width=1)

    # 底部魔法阵水印
    draw_magic_circle(d, (600, 1330), 132, theme, alpha=58)

    img = Image.alpha_composite(img.convert('RGBA'), layer)
    img = Image.alpha_composite(img, draw_emblem(img, LAYOUT['emblem_center'],
                                                 LAYOUT['emblem_radius'], theme, seed=seed))
    return img.convert('RGB')


def build_back(theme_key, seed=21):
    theme = THEMES[theme_key]
    rng = random.Random(seed)
    img = vertical_gradient((CARD_W, CARD_H), theme['bg_bottom'], theme['bg_mid'], theme['bg_top'])
    img = add_radial_glow(img, (600, 470), 560, theme['glow'], 0.5)
    img = overlay_lattice(img, 62, (255, 255, 255), 9)
    img = overlay_stars(img, rng, 150)

    layer = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    draw_frame(d, theme, LAYOUT['frame_inset'])
    draw_magic_circle(d, (600, 470), 250, theme, alpha=40)
    for i in range(3):
        y = 150 + i * 8
        d.line([300, y, 900, y], fill=tuple(list(theme['frame_soft']) + [60]), width=2)

    # 背面说明板
    plate_box = LAYOUT['back_plate']
    draw_plate(d, plate_box, theme, radius=LAYOUT['back_plate_radius'])
    for key, cfg in LAYOUT['back_texts'].items():
        lx, ly = cfg['label_pos']
        d.rectangle([lx, ly - 32, lx + 6, ly + 8], fill=theme['frame'])
        draw_dotted_value_line(d, lx, ly + 30, plate_box[2] - 48, theme, alpha=70)

    f_sub = font(LAYOUT['subtitle_size'])
    center_text(d, (600, 1596), theme['subtitle'], f_sub, theme['text_dim'])
    img = Image.alpha_composite(img.convert('RGBA'), layer)
    img = Image.alpha_composite(img, draw_emblem(img, LAYOUT['back_emblem_center'],
                                                 LAYOUT['back_emblem_radius'], theme, seed=seed + 3))
    return img.convert('RGB')


# ---------------------------------------------------------------- 预览（画上假数据）
def render_preview(front, back, theme_key, out_path):
    """把模板 + 假数据合成一张预览，方便肉眼确认版式"""
    theme = THEMES[theme_key]
    sample = {
        'name': '星野 澪',
        'roman': 'HOSHINO MIO',
        'race': '精灵 / Elf',
        'sex': '女',
        'birth': '星历 1042.07.19',
        'org': '银月公会 第七支部',
        'addr': '艾尔尼亚大陆 · 星见市月读区',
        'code': '110107104207193041',
        'life_l': '制作·社团',
        'life_l_v': '星见学园 美术部',
        'life_r': '企划期间',
        'life_r_v': '星历1042-1047',
    }
    img = front.copy()
    d = ImageDraw.Draw(img)
    d.text(LAYOUT['name_pos'], sample['name'], font=font(LAYOUT['name_size']), fill=theme['text'])
    d.text(LAYOUT['roman_pos'], sample['roman'], font=font(LAYOUT['roman_size']), fill=theme['text_dim'])
    values = {'race': sample['race'], 'sex': sample['sex'], 'birth': sample['birth'],
              'org': sample['org'], 'addr': sample['addr']}
    for row in LAYOUT['rows']:
        x, y = row['value_pos']
        d.text((x, y - 34), values[row['key']], font=font(row['size']), fill=theme['text'])

    cb = LAYOUT['code_band']
    d.text(LAYOUT['code_label_pos'], '世界唯一编号', font=font(LAYOUT['code_label_size']), fill=theme['text_dim'])
    d.text(LAYOUT['code_pos'], sample['code'], font=font(LAYOUT['code_size'], mono=True), fill=theme['text'])

    fl, fr = LAYOUT['footer_boxes']
    d.text((fl[0] + 18, fl[1] + 12), sample['life_l'], font=font(LAYOUT['footer_label_size']), fill=theme['text_dim'])
    d.text((fl[0] + 18, fl[1] + 48), sample['life_l_v'], font=font(LAYOUT['footer_value_size']), fill=theme['text'])
    d.text((fr[0] + 18, fr[1] + 12), sample['life_r'], font=font(LAYOUT['footer_label_size']), fill=theme['text_dim'])
    d.text((fr[0] + 18, fr[1] + 48), sample['life_r_v'], font=font(LAYOUT['footer_value_size']), fill=theme['text'])
    center_text(d, LAYOUT['notice_center'], '本卡为虚构设定，仅用于同人创作与角色扮演',
                font(LAYOUT['notice_size']), theme['text_dim'])

    img2 = back.copy()
    d2 = ImageDraw.Draw(img2)
    back_values = {'org': '星见学园 美术部', 'life': '星历1042-1047', 'mobile': '◇ 星语-0731'}
    for key, cfg in LAYOUT['back_texts'].items():
        lx, ly = cfg['label_pos']
        d2.text((lx, ly - 40), cfg['label'], font=font(30), fill=theme['text_dim'])
        d2.text((lx, ly), back_values[key], font=font(cfg['size']), fill=theme['text'])

    sheet = Image.new('RGB', (CARD_W * 2 + 60, CARD_H + 40), (18, 18, 22))
    sheet.paste(img, (20, 20))
    sheet.paste(img2, (CARD_W + 40, 20))
    sheet.save(out_path)
    return out_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', action='append', default=[],
                        help='额外输出目录（可多次指定），例如另一个仓库的 assets/img/card')
    args = parser.parse_args()

    default_out = os.path.join(ROOT, 'assets', 'img', 'card')
    out_dirs = [default_out] + [os.path.abspath(p) for p in args.out]

    images = {}
    for key in THEMES:
        images[(key, 'front')] = build_front(key)
        images[(key, 'back')] = build_back(key)

    for out_dir in out_dirs:
        os.makedirs(out_dir, exist_ok=True)
        for (key, side), img in images.items():
            path = os.path.join(out_dir, '%s-%s.png' % (key, side))
            img.save(path, optimize=True)
            print('写出 %s  (%d x %d)' % (path, img.size[0], img.size[1]))

    # 预览（带假数据），放在 tools/preview 下便于肉眼验收
    preview_dir = os.path.join(ROOT, 'tools', 'preview')
    os.makedirs(preview_dir, exist_ok=True)
    for key in THEMES:
        path = os.path.join(preview_dir, 'preview-%s.png' % key)
        render_preview(images[(key, 'front')], images[(key, 'back')], key, path)
        print('预览 %s' % path)

    # 版式说明（坐标表）
    layout_path = os.path.join(preview_dir, 'LAYOUT.md')
    with open(layout_path, 'w', encoding='utf-8') as fp:
        fp.write('# 卡面版式坐标（2 倍图 %d x %d）\n\n' % (CARD_W, CARD_H))
        fp.write('Tauri canvas 为 600 x 838，绘制时坐标/字号统一 × 0.5。\n\n')
        fp.write('```json\n%s\n```\n' % json.dumps(LAYOUT, ensure_ascii=False, indent=2))
    print('版式表 %s' % layout_path)


if __name__ == '__main__':
    sys.exit(main())
