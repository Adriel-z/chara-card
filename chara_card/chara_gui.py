"""角色设定卡 / 异世界来客证 的绘制与界面。

版面分三层：

1. **底图**：``assets/img/card/{chara,isekai}-{front,back}.png``（1200 × 1676），
   由 ``tools/make_card_templates.py`` 生成，只画框、底色、装饰与行标签。
2. **立绘**：用户选择的头像 → 可选抠图（``change_background`` / ``face_opencv``）
   → 贴进 ``LAYOUT['portrait_box']`` 指定的立绘窗。
3. **文字**：全部按 ``card_layout.LAYOUT`` 的锚点绘制（有测试与 tools 的坐标表逐项比对）。

输出不再是一张 A4 2480 × 3508，而是**正面 / 背面各一张**，且各带彩色与黑白两种，
共 4 个文件（文件名见 :func:`output_names`）。
"""
import os
import sys
import threading
import tkinter
import traceback
from tkinter.filedialog import *
from tkinter.messagebox import *
from tkinter.ttk import *

import PIL.Image as PImage
import cv2
import numpy
from PIL import ImageChops, ImageDraw, ImageFont

from chara_card import (
    card_layout,
    chara_data,
    custom_utils,
    face_opencv,
    loading_alert,
)
from utils import res_util

FACE_IMAGE_NAME = 'out-face.png'

# 卡面尺寸与立绘窗（数值全部来自 card_layout）
CARD_SIZE = card_layout.CARD_SIZE
PORTRAIT_BOX = card_layout.PORTRAIT_BOX
PORTRAIT_AREA = card_layout.PORTRAIT_AREA
# 立绘缩放后的尺寸 (宽, 高)
PORTRAIT_SIZE = card_layout.PORTRAIT_SIZE
# 立绘粘贴位置 (top, left)，与 change_background 的 center 参数同序
PORTRAIT_POS = card_layout.PORTRAIT_POS

# 默认（角色设定卡）的 4 个输出文件名；异世界来客证把前缀换成 isekai
FRONT_COLOR_IMAGE_NAME = 'chara-front-color.png'
FRONT_BW_IMAGE_NAME = 'chara-front-bw.png'
BACK_COLOR_IMAGE_NAME = 'chara-back-color.png'
BACK_BW_IMAGE_NAME = 'chara-back-bw.png'

# 输出文件名的四种角色（键名与 build_card 返回的字典一致）
OUTPUT_KEYS = ('front_color', 'front_bw', 'back_color', 'back_bw')


def set_entry_value(entry, value):
    entry.delete(0, tkinter.END)
    entry.insert(0, value)


def output_names(card_type=card_layout.DEFAULT_CARD_TYPE):
    """四种输出的文件名：``chara-front-color.png`` 等（卡面 / 卡背 × 彩色 / 黑白）"""
    return {
        'front_color': '%s-front-color.png' % card_type,
        'front_bw': '%s-front-bw.png' % card_type,
        'back_color': '%s-back-color.png' % card_type,
        'back_bw': '%s-back-bw.png' % card_type,
    }


def card_type_by_name(name):
    """按界面上的中文名反查卡面种类键（角色设定卡 / 异世界来客证）"""
    for key, cfg in card_layout.CARD_TYPES.items():
        if cfg['name'] == name:
            return key
    return card_layout.DEFAULT_CARD_TYPE


# ---------------------------------------------------------------- 字体与文字排版
def font_path(name):
    return res_util.get_assets_path('fonts/' + name)


def load_font(size, name=card_layout.FONT_MAIN):
    return ImageFont.truetype(font_path(name), int(size))


def fit_font(text, max_width, size, name=card_layout.FONT_MAIN, min_size=14):
    """按可用像素宽度收缩字号，保证长文本不越出版面。"""
    size = int(size)
    while size > min_size:
        font = load_font(size, name)
        if font.getlength(text) <= max_width:
            return font
        size -= 2
    return load_font(min_size, name)


def draw_text_fit(draw, xy, text, max_width, size, fill, name=card_layout.FONT_MAIN):
    """左对齐绘制，宽度不够时自动缩字号"""
    draw.text(xy, text, font=fit_font(text, max_width, size, name), fill=fill)


def wrap_text(text, font, max_width, max_lines=2, ellipsis='…'):
    """按像素宽度折行；行数超出 max_lines 时并入末行并截断加省略号。"""
    lines = []
    current = ''
    for char in text:
        candidate = current + char
        if current and font.getlength(candidate) > max_width:
            lines.append(current)
            current = char
        else:
            current = candidate
    if current:
        lines.append(current)

    if len(lines) <= max_lines:
        return lines

    kept = lines[:max_lines]
    kept[-1] = kept[-1] + ''.join(lines[max_lines:])
    tail = kept[-1]
    while tail and font.getlength(tail + ellipsis) > max_width:
        tail = tail[:-1]
    kept[-1] = tail + ellipsis
    return kept


def center_text(draw, xy, text, font, fill):
    """以 xy 为中心绘制文本（与模板生成脚本里的同名函数一致）"""
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    draw.text(
        (xy[0] - (right - left) / 2 - left, xy[1] - (bottom - top) / 2 - top),
        text,
        font=font,
        fill=fill,
    )


# ---------------------------------------------------------------- 头像处理
def pil_to_cv_bgra(image):
    """PIL 图像转 4 通道 BGRA 数组。

    这里显式先把图像统一成 RGBA 再转换：原实现直接把 PIL 原图交给
    cv2.COLOR_RGBA2BGRA，对 jpg（3 通道）能依赖 OpenCV 隐式的补 alpha 行为跑通
    （已实测 cv2 4.10 / 5.0 下结果与显式转换完全一致），
    但把通道数写清楚可以避免以后换 OpenCV 版本时行为漂移。
    """
    if image.mode != 'RGBA':
        image = image.convert('RGBA')
    return cv2.cvtColor(numpy.asarray(image), cv2.COLOR_RGBA2BGRA)


def cv_bgra_to_pil(array):
    return PImage.fromarray(cv2.cvtColor(array, cv2.COLOR_BGRA2RGBA))


def change_background(img, img_back, zoom_size, center):
    """纯色背景去背：把 img 缩放到 zoom_size 后贴到 img_back 的 center 位置。

    左上角像素被当作背景色（logo 抠图法），背景像素保留 img_back 原样。
    """
    # 缩放
    img = cv2.resize(img, zoom_size)
    rows, cols, channels = img.shape

    # 转换hsv
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # 获取mask
    diff = [5, 30, 30]
    gb = hsv[0, 0]
    lower_blue = numpy.array(gb - diff)
    upper_blue = numpy.array(gb + diff)
    mask = cv2.inRange(hsv, lower_blue, upper_blue)

    # 腐蚀膨胀
    erode = cv2.erode(mask, None, iterations=1)
    dilate = cv2.dilate(erode, None, iterations=1)

    # 粘贴
    # 防止越界：头像超出底图时按交集裁剪，而不是直接抛下标错误
    top, left = center
    rows = min(rows, img_back.shape[0] - top)
    cols = min(cols, img_back.shape[1] - left)
    if rows <= 0 or cols <= 0:
        return img_back

    # 用布尔掩码一次性写入，等价于原来的逐像素循环（0 代表黑色的点），
    # 但立绘不再需要几十万次 Python 层循环。
    region = img_back[top:top + rows, left:left + cols]
    foreground = dilate[:rows, :cols] == 0
    region[foreground] = img[:rows, :cols][foreground]

    return img_back


def rounded_mask(size, radius, scale=4):
    """圆角矩形蒙版（255 = 保留），4 倍超采样后再缩小，避免锯齿"""
    width, height = size
    big = PImage.new('L', (width * scale, height * scale), 0)
    ImageDraw.Draw(big).rounded_rectangle(
        [0, 0, width * scale - 1, height * scale - 1], radius=radius * scale, fill=255
    )
    return big.resize(size, PImage.Resampling.LANCZOS)


def load_avatar(avatar_path, tips, auto_bg=True, crop_face=True):
    """读头像，必要时先抠人脸。

    抠取人脸失败时必须回退原图，不能去读上一次运行残留的 out-face.png ——
    那个文件是上一轮的产物，盲目打开会把它当成这一次的结果（已有修复，勿改坏）。
    """
    avatar = PImage.open(avatar_path)
    if not (auto_bg and crop_face):
        return avatar
    if face_opencv.crop_face_opencv(avatar_path, FACE_IMAGE_NAME):
        return PImage.open(FACE_IMAGE_NAME)
    tips.append('未检测到人脸，已改用原图处理')
    return avatar


def composite_portrait(card_image, avatar, template, auto_bg=True):
    """把立绘贴进立绘窗，并把四角还原成模板（模板画的是圆角窗）"""
    if auto_bg:
        avatar_array = pil_to_cv_bgra(avatar)
        card_array = pil_to_cv_bgra(card_image)
        card_array = change_background(avatar_array, card_array, PORTRAIT_SIZE, PORTRAIT_POS)
        card_image = cv_bgra_to_pil(card_array)
    else:
        avatar = avatar.convert('RGBA').resize(PORTRAIT_SIZE)
        card_image = card_image.convert('RGBA')
        card_image.paste(avatar, (PORTRAIT_POS[1], PORTRAIT_POS[0]), mask=avatar)

    # 方角立绘会盖住模板的立绘窗描边，这里把圆角外的像素还原
    inverse = ImageChops.invert(rounded_mask(PORTRAIT_SIZE, card_layout.PORTRAIT_RADIUS))
    card_image.paste(template.crop(PORTRAIT_AREA), PORTRAIT_AREA[:2], inverse)
    return card_image


# ---------------------------------------------------------------- 正面 / 背面文字
def draw_front(image, id_info, theme):
    """卡面文字：角色名 / 原点罗马字 / 5 行设定 / 角色编号 / 页脚双板 / 底部小字"""
    draw = ImageDraw.Draw(image)
    layout = card_layout.LAYOUT

    # 角色名（模板 name_pos 是左对齐锚点）
    name = id_info.get('name', '')
    if name:
        draw_text_fit(
            draw, layout['name_pos'], name,
            card_layout.PORTRAIT_BOX[0] - layout['name_pos'][0] - 24,
            layout['name_size'], theme['text'],
        )

    # 原点罗马字（异世界来客证的“来客出处”，如 ERNIA · ERN）
    roman = id_info.get('roman', '')
    if roman:
        draw_text_fit(
            draw, layout['roman_pos'], roman,
            card_layout.PORTRAIT_BOX[0] - layout['roman_pos'][0] - 24,
            layout['roman_size'], theme['text_dim'],
        )

    # 种族 / 性别 / 诞生历 / 所属 / 定居地
    values = {
        'race': id_info.get('race', ''),
        'sex': id_info.get('sex', ''),
        'birth': id_info.get('birth', ''),
        'org': id_info.get('org', ''),
        'addr': id_info.get('addr', ''),
    }
    for row in layout['rows']:
        text = values.get(row['key'], '')
        if not text:
            continue
        x, y = row['value_pos']
        size = row['size']
        # 诞生历用方正黑体（与旧版出生日期一致），其余用黑体
        font_name = card_layout.FONT_BIRTH if row['key'] == 'birth' else card_layout.FONT_MAIN
        max_width = row.get('wrap') or (card_layout.ROW_VALUE_RIGHT - x)
        font = fit_font(text, max_width, size, font_name)
        # 模板把值区基线排在 label_pos 下方一点，这里统一上移 34px 对齐
        for index, line in enumerate(wrap_text(text, font, max_width, max_lines=2)):
            draw.text((x, y - 34 + index * (size + 8)), line, font=font, fill=theme['text'])

    # 角色编号（OCR-B 字体，沿用原实现的同款字体）
    band = layout['code_band']
    draw.text(
        layout['code_label_pos'], card_layout.CODE_LABEL,
        font=load_font(layout['code_label_size']), fill=theme['text_dim'],
    )
    code = id_info.get('code', '')
    if code:
        draw_text_fit(
            draw, layout['code_pos'], code,
            band[2] - layout['code_pos'][0] - 12,
            layout['code_size'], theme['text'], card_layout.FONT_MONO,
        )

    # 页脚双板：制作·社团 / 企划期间
    org_label, life_label = card_layout.FOOTER_LABELS
    footers = (
        (layout['footer_boxes'][0], org_label, id_info.get('org', '')),
        (layout['footer_boxes'][1], life_label, id_info.get('life', '')),
    )
    for box, label, value in footers:
        draw.text(
            (box[0] + 18, box[1] + 12), label,
            font=load_font(layout['footer_label_size']), fill=theme['text_dim'],
        )
        if value:
            draw_text_fit(
                draw, (box[0] + 18, box[1] + 48), value,
                box[2] - box[0] - 36, layout['footer_value_size'], theme['text'],
            )

    # 底部小字免责说明
    notice_font = fit_font(
        card_layout.NOTICE_TEXT, card_layout.CARD_W - 2 * card_layout.LAYOUT['frame_inset'] - 20,
        layout['notice_size'],
    )
    center_text(draw, layout['notice_center'], card_layout.NOTICE_TEXT, notice_font, theme['text_dim'])
    return image


def draw_back(image, id_info, theme):
    """卡背文字：制作·社团（= 所属）/ 企划期间 / 联络印记"""
    draw = ImageDraw.Draw(image)
    layout = card_layout.LAYOUT
    plate = layout['back_plate']
    values = {
        'org': id_info.get('org', ''),
        'life': id_info.get('life', ''),
        'mobile': id_info.get('mobile', ''),
    }
    for key, cfg in layout['back_texts'].items():
        lx, ly = cfg['label_pos']
        draw.text(
            (lx, ly - 40), cfg['label'],
            font=load_font(card_layout.BACK_LABEL_SIZE), fill=theme['text_dim'],
        )
        value = values.get(key, '')
        if value:
            draw_text_fit(draw, (lx, ly), value, plate[2] - 48 - lx, cfg['size'], theme['text'])
    return image


# ---------------------------------------------------------------- 合成入口
def open_template(card_type, side):
    """打开卡面底图（side: front / back）"""
    cfg = card_layout.CARD_TYPES[card_type]
    return PImage.open(res_util.get_assets_path(cfg[side])).convert('RGB')


def normalize_info(id_info):
    """补全可推导的字段：诞生历、原点罗马字、联络印记。"""
    info = dict(id_info)
    if not info.get('birth') and info.get('year'):
        info['birth'] = chara_data.format_birth(info.get('year'), info.get('month'), info.get('day'))
    if not info.get('roman') and info.get('origin'):
        info['roman'] = chara_data.origin_roman(info['origin'])
    if not info.get('mobile'):
        info['mobile'] = chara_data.random_contact()
    return info


def build_card(card_type, id_info, avatar_path=None, auto_bg=True, crop_face=True):
    """绘制一张卡的正面与背面（纯函数，不依赖界面，便于测试与复用）。

    :param card_type: ``chara``（角色设定卡）或 ``isekai``（异世界来客证）
    :param id_info: 设定字典，键为
        ``name`` / ``sex`` / ``race`` / ``birth``（或 year+month+day）/ ``addr`` /
        ``code`` / ``org`` / ``life`` / ``origin``（或直接给 ``roman``）/ ``mobile``
    :param avatar_path: 头像图片路径；为 None 时只输出底图 + 文字（不贴立绘）
    :param auto_bg: 是否自动抠图（纯色背景去背）
    :param crop_face: 是否只抠取人脸（仅在 auto_bg 为真时生效）
    :return: (图像字典, 提示信息列表)，图像字典的键见 :data:`OUTPUT_KEYS`
    """
    if card_type not in card_layout.CARD_TYPES:
        raise ValueError('未知卡面种类：%s' % card_type)

    tips = []
    info = normalize_info(id_info)
    theme = card_layout.THEMES[card_type]

    front_template = open_template(card_type, 'front')
    back_template = open_template(card_type, 'back')

    front = front_template
    if avatar_path:
        avatar = load_avatar(avatar_path, tips, auto_bg=auto_bg, crop_face=crop_face)
        front = composite_portrait(front, avatar, front_template, auto_bg=auto_bg)

    draw_front(front, info, theme)
    draw_back(back_template, info, theme)

    # 立绘合成会把正面转成 RGBA（贴图带 alpha），这里统一回不透明的 RGB，
    # 免得存出来的 PNG 白带一个恒为 255 的 alpha 通道
    front = front.convert('RGB')

    images = {
        'front_color': front,
        'front_bw': front.convert('L'),
        'back_color': back_template,
        'back_bw': back_template.convert('L'),
    }
    return images, tips


class CardGen:
    """角色设定卡生成器（tkinter 界面）"""

    def __init__(self):
        self.root = None
        self.f_name = None
        self.loading_bar = None

    # ------------------------------------------------------------ 随机设定
    def random_data(self):
        info = chara_data.random_card_info()
        set_entry_value(self.eName, info['name'])
        set_entry_value(self.eSex, info['sex'])
        set_entry_value(self.eRace, info['race'])
        set_entry_value(self.eYear, info['year'])
        set_entry_value(self.eMon, info['month'])
        set_entry_value(self.eDay, info['day'])
        set_entry_value(self.eAddr, info['addr'])
        set_entry_value(self.eCode, info['code'])
        set_entry_value(self.eOrg, info['org'])
        set_entry_value(self.eOrigin, info['origin'])
        set_entry_value(self.eLife, info['life'])

    # ------------------------------------------------------------ 生成流程
    def generator_image(self):
        filetypes = [
            ("图片文件", "*.jpg *.jpeg *.png *.bmp"),
            ("所有文件", "*.*")  # 可选：允许选择所有文件
        ]
        self.f_name = askopenfilename(initialdir=os.getcwd(), title='选择立绘', filetypes=filetypes)
        if len(self.f_name) == 0:
            return

        self.loading_bar = loading_alert.LoadingBar(title="提示", content="图片正在生成...")
        self.loading_bar.show(self.root)

        # 开启新线程保持滚动条显示
        wait_thread = threading.Thread(target=self.handle_image_e)
        wait_thread.start()

    def handle_image_e(self):
        try:
            self.handle_image()
        except Exception as e:
            # 打印完整的异常信息
            traceback.print_exc()
            self.loading_bar.close()
            showinfo('错误', str(e))

    def collect_info(self):
        """把界面上的输入整理成 build_card 需要的设定字典"""
        year = self.eYear.get()
        month = self.eMon.get()
        day = self.eDay.get()
        return {
            'name': self.eName.get(),
            'sex': self.eSex.get(),
            'race': self.eRace.get(),
            'year': year,
            'month': month,
            'day': day,
            'birth': chara_data.format_birth(year, month, day),
            'addr': self.eAddr.get(),
            'code': self.eCode.get(),
            'org': self.eOrg.get(),
            'origin': self.eOrigin.get(),
            'life': self.eLife.get(),
        }

    def handle_image(self):
        card_type = card_type_by_name(self.eCardType.get())
        images, tips = build_card(
            card_type,
            self.collect_info(),
            self.f_name,
            auto_bg=bool(self.eBgVar.get()),
            crop_face=bool(self.eFaceVar.get()),
        )

        # 保存到绝对路径并把路径显示出来，避免打包成 exe 后用户找不到生成的文件
        names = output_names(card_type)
        paths = []
        for key in OUTPUT_KEYS:
            path = os.path.abspath(names[key])
            images[key].save(path)
            paths.append(path)

        print('文件已生成：\n%s' % '\n'.join(paths))
        self.loading_bar.close()
        message = '文件已生成到：\n%s' % '\n'.join(paths)
        if len(tips) > 0:
            message = message + '\n\n提示：' + '；'.join(tips)
        showinfo('成功', message)

    # ------------------------------------------------------------ 界面
    def show_ui(self, root):
        self.root = root
        root.title(card_layout.WINDOW_TITLE)
        root.resizable(width=False, height=False)

        Label(root, text=card_layout.NOTICE_TEXT, wraplength=520, justify=tkinter.LEFT,
              foreground="#FF0000").grid(row=0, column=0, sticky=tkinter.W, padx=3, pady=3, columnspan=6)
        link = Label(root, text='获取帮助:', cursor='hand2', foreground="blue")
        link.grid(row=1, column=0, sticky=tkinter.W, padx=3, pady=3, columnspan=6)
        link.bind("<Button-1>", custom_utils.open_url)

        Label(root, text='角色名:').grid(row=2, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eName = Entry(root, width=8)
        self.eName.grid(row=2, column=1, sticky=tkinter.W, padx=3, pady=3)
        Label(root, text='性别:').grid(row=2, column=2, sticky=tkinter.W, padx=3, pady=3)
        self.eSex = Entry(root, width=8)
        self.eSex.grid(row=2, column=3, sticky=tkinter.W, padx=3, pady=3)
        Label(root, text='种族:').grid(row=2, column=4, sticky=tkinter.W, padx=3, pady=3)
        self.eRace = Entry(root, width=8)
        self.eRace.grid(row=2, column=5, sticky=tkinter.W, padx=3, pady=3)

        Label(root, text='诞生年:').grid(row=3, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eYear = Entry(root, width=8)
        self.eYear.grid(row=3, column=1, sticky=tkinter.W, padx=3, pady=3)
        Label(root, text='月:').grid(row=3, column=2, sticky=tkinter.W, padx=3, pady=3)
        self.eMon = Entry(root, width=8)
        self.eMon.grid(row=3, column=3, sticky=tkinter.W, padx=3, pady=3)
        Label(root, text='日:').grid(row=3, column=4, sticky=tkinter.W, padx=3, pady=3)
        self.eDay = Entry(root, width=8)
        self.eDay.grid(row=3, column=5, sticky=tkinter.W, padx=3, pady=3)

        Label(root, text='定居地:').grid(row=4, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eAddr = Entry(root, width=32)
        self.eAddr.grid(row=4, column=1, sticky=tkinter.W, padx=3, pady=3, columnspan=5)

        Label(root, text='角色编号:').grid(row=5, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eCode = Entry(root, width=32)
        self.eCode.grid(row=5, column=1, sticky=tkinter.W, padx=3, pady=3, columnspan=5)

        Label(root, text='所属:').grid(row=6, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eOrg = Entry(root, width=32)
        self.eOrg.grid(row=6, column=1, sticky=tkinter.W, padx=3, pady=3, columnspan=5)

        Label(root, text='原点:').grid(row=7, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eOrigin = Entry(root, width=32)
        self.eOrigin.grid(row=7, column=1, sticky=tkinter.W, padx=3, pady=3, columnspan=5)

        Label(root, text='企划期间:').grid(row=8, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eLife = Entry(root, width=32)
        self.eLife.grid(row=8, column=1, sticky=tkinter.W, padx=3, pady=3, columnspan=5)

        Label(root, text='卡面:').grid(row=9, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eCardType = Combobox(root, width=14, state='readonly', values=card_layout.CARD_TYPE_NAMES)
        self.eCardType.set(card_layout.CARD_TYPES[card_layout.DEFAULT_CARD_TYPE]['name'])
        self.eCardType.grid(row=9, column=1, sticky=tkinter.W, padx=3, pady=3, columnspan=2)

        Label(root, text='选项:').grid(row=10, column=0, sticky=tkinter.W, padx=3, pady=3)
        self.eBgVar = tkinter.IntVar()
        self.eBgVar.set(1)
        self.ebgBtn = Checkbutton(root, text='自动抠图', variable=self.eBgVar)
        self.ebgBtn.grid(row=10, column=1, sticky=tkinter.W, padx=3, pady=3)

        self.eFaceVar = tkinter.IntVar()
        self.eFaceVar.set(1)
        self.eFaceBtn = Checkbutton(root, text='抠取人脸', variable=self.eFaceVar)
        self.eFaceBtn.grid(row=10, column=2, sticky=tkinter.W, padx=3, pady=3, columnspan=2)

        random_btn = Button(root, text='随机', width=8, command=self.random_data)
        random_btn.grid(row=11, column=0, sticky=tkinter.W, padx=16, pady=3, columnspan=2)
        generator_btn = Button(root, text='选择立绘并生成', width=24, command=self.generator_image)
        generator_btn.grid(row=11, column=2, sticky=tkinter.W, padx=1, pady=3, columnspan=4)

        # 触发随机生成
        self.random_data()

    def run(self):
        root = tkinter.Tk()
        self.show_ui(root)
        ico_path = res_util.get_assets_path('img/logo.ico')
        root.iconbitmap(ico_path)
        root.protocol('WM_DELETE_WINDOW', lambda: sys.exit(0))
        root.mainloop()
