"""虚构世界观数据：大陆 / 都市 / 街区、团体、异世界原点，以及随机设定生成。

数据文件（均已生成好，不要重新生成）：``raw/json/region.json``、
``raw/json/faction.json``、``raw/json/origin.json``。

* ``region.json``  三级行政区：大陆(type=1) → 都市(type=2) → 街区(type=3)，
  字段与原来的 ``city.json`` 一致（``code`` / ``name`` / ``fullName`` / ``parentCode`` /
  ``type`` / ``child``）
* ``faction.json`` 30 个团体，字段 ``name`` / ``type``
* ``origin.json``  30 个异世界 / 国度，字段 ``name`` / ``roman`` / ``abbr2`` /
  ``abbr3`` / ``code3``

本模块只负责“取数据 + 拼文案”，不依赖界面，也不依赖 ``chara_code``（避免循环 import）。
"""
import json
import os
import random

from chara_card import utils

# 本仓库的资源目录叫 raw（nuitka 分支叫 assets）
RAW_DIR = os.path.join(utils.get_base_path(), 'raw')

REGION_JSON = 'region.json'
FACTION_JSON = 'faction.json'
ORIGIN_JSON = 'origin.json'

# 星历：诞生年 / 诞生日的纪年名（模板行标签写的是“诞生历”）
ERA_NAME = '星历'

# 二次元町名：与 faction.json 里的团体名不重复，用于拼第 3 级街区的街名。
# 定居地格式：``月读区 · 银铃町 7``（街区名 · 町名 门牌）
STREET_NAMES = [
    '银铃町', '白鸦坂', '月见小路', '风车街道', '灯雾巷',
    '绯樱台', '星屑坡', '雾雨桥', '旧钟巷', '猫尾横丁',
    '琉璃町', '黄昏码头', '雷鸣大道', '雪花径', '云海阶梯',
    '琥珀巷', '夜莺座', '纸灯坂', '银沙汀', '回声广场',
    '青蔷薇街', '落星胡同', '镜湖堤', '焰枫道', '白鲸港',
]

# 种族：只放常用汉字（字体 hei/fzhei 都能画出来），2~4 字
RACES = [
    '人类', '精灵', '高等精灵', '半精灵', '兽人',
    '猫又', '狐族', '龙裔', '天使', '堕天使',
    '恶魔', '吸血鬼', '人偶', '机械义体', '亚人',
    '海族', '妖精', '亡灵', '巫妖', '狼人',
    '半身人', '巨人', '星灵', '影族', '时之民',
]

# 联络印记的前缀（``星语 4821-0937``）
CONTACT_PREFIXES = ['星语', '月纹', '回声', '铃音', '幻镜']

_cache = {}


def _load(filename):
    """读取 raw/json 下的 json（带缓存）。"""
    if filename not in _cache:
        path = os.path.join(RAW_DIR, 'json', filename)
        with open(path, encoding='utf-8') as fp:
            _cache[filename] = json.load(fp)
    return _cache[filename]


def regions():
    """大陆列表（``region.json`` 顶层数组）"""
    return _load(REGION_JSON)


def factions():
    """团体列表"""
    return _load(FACTION_JSON)


def origins():
    """异世界 / 国度列表"""
    return _load(ORIGIN_JSON)


def _walk_districts(nodes, parents, out):
    for node in nodes:
        chain = parents + [node]
        children = node.get('child')
        if children:
            _walk_districts(children, chain, out)
        else:
            # 叶子节点即 6 位地区码的街区（三级节点）
            out.append({
                'code': node['code'],
                'name': node['name'],
                'fullName': node.get('fullName', node['name']),
                'city': chain[-2]['name'] if len(chain) > 1 else '',
                'continent': chain[0]['name'],
            })


def all_districts():
    """所有街区（三级节点），每项含 code / name / fullName / city / continent"""
    out = []
    _walk_districts(regions(), [], out)
    return out


def random_district():
    """随机取一个街区"""
    return random.choice(all_districts())


def random_area_code():
    """随机取一个 6 位地区码（角色编号的前 6 位）"""
    return random_district()['code']


def random_faction():
    """随机取一个团体的名字（所属 / 制作·社团）"""
    return random.choice(factions())['name']


def random_origin():
    """随机取一个异世界 / 国度"""
    return random.choice(origins())


def origin_roman(origin_name):
    """由异世界名反查罗马字，拼成卡面副行的 ``ERNIA · ERN``。

    查不到（用户手填了别的世界）时退化为大写原文，仍然能画出来。
    """
    if not origin_name:
        return ''
    for origin in origins():
        if origin['name'] == origin_name:
            return '%s · %s' % (origin['roman'].upper(), origin['abbr3'])
    return origin_name.upper()


def random_street():
    """随机取一个二次元町名"""
    return random.choice(STREET_NAMES)


def random_addr(district=None):
    """随机定居地：``月读区 · 银铃町 7``（街区 · 町名 门牌）"""
    if district is None:
        district = random_district()
    return '%s · %s %d' % (district['name'], random_street(), random.randint(1, 99))


def random_race():
    """随机种族"""
    return random.choice(RACES)


def format_birth(year, month, day):
    """诞生历：``星历 1042.07.19``"""
    try:
        return '%s %04d.%02d.%02d' % (ERA_NAME, int(year), int(month), int(day))
    except (TypeError, ValueError):
        # 用户手填了非数字时原样拼接，不要因为一行数据就崩掉整张卡
        return '%s %s.%s.%s' % (ERA_NAME, year, month, day)


def random_contact():
    """随机联络印记：``星语 4821-0937``"""
    return '%s %04d-%04d' % (random.choice(CONTACT_PREFIXES), random.randint(0, 9999), random.randint(0, 9999))


def random_card_info():
    """一次性凑齐一张卡需要的全部随机设定（界面“随机”按钮用）。"""
    # 局部 import：chara_code 在模块层 import 本模块，这里反过来只能延迟到调用时
    from chara_card import chara_code, name_utils

    person = name_utils.random_name()
    district = random_district()
    year = random.randint(1000, 1100)
    month = random.randint(1, 12)
    day = chara_code.random_day(year, month)
    return {
        'name': person['name_full'],
        'sex': person['sex_text'],
        'race': random_race(),
        'year': year,
        'month': month,
        'day': day,
        'birth': format_birth(year, month, day),
        'addr': random_addr(district),
        'area_code': district['code'],
        'code': chara_code.random_card_no(
            prefix=district['code'], year=str(year), month=str(month), day=str(day)
        ),
        'org': random_faction(),
        'origin': random_origin()['name'],
        'life': '%s-%s' % (chara_code.get_start_time(), chara_code.get_expire_time()),
    }
