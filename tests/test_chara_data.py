"""虚构世界观数据（地区 / 团体 / 异世界原点）与随机设定的测试。"""
import os
import re

import pytest

from chara_card import card_layout, chara_code, chara_data, name_utils
from utils import res_util

# 必须彻底消失的现实信息（原来的默认值就是这些）
REAL_WORLD_STRINGS = ['四川省', '成都市', '武侯区', '锦江分局', '益州大道', '复城国际', '公安局', '513701']


def test_region_data_is_three_levels():
    continents = chara_data.regions()
    assert len(continents) >= 3
    for continent in continents:
        for city in continent['child']:
            assert city['code'][:2] == continent['code'][:2]
            for district in city['child']:
                assert district['code'][:4] == city['code'][:4]
                assert district.get('child') is None


def test_all_districts_are_six_digit_leaves():
    districts = chara_data.all_districts()
    assert len(districts) >= 20
    for district in districts:
        assert len(district['code']) == 6
        assert district['code'].isdigit()
        assert district['name']
        assert district['city']
        assert district['continent']


def test_factions_and_origins_are_fictional():
    factions = chara_data.factions()
    origins = chara_data.origins()
    assert len(factions) >= 20
    assert len(origins) >= 20
    for faction in factions:
        assert faction['name'] and faction['type']
    for origin in origins:
        assert origin['name'] and origin['roman'] and origin['abbr3']


def test_street_names_are_not_faction_names():
    faction_names = {faction['name'] for faction in chara_data.factions()}
    for street in chara_data.STREET_NAMES:
        assert street not in faction_names


def test_random_addr_format():
    pattern = re.compile(r'^.+ · .+ \d{1,2}$')
    for _ in range(50):
        addr = chara_data.random_addr()
        assert pattern.match(addr), addr
        # 前半段必须是 region.json 里的街区名，后半段必须是内置町名
        district_name, _, rest = addr.partition(' · ')
        assert district_name in {d['name'] for d in chara_data.all_districts()}
        assert rest.rsplit(' ', 1)[0] in chara_data.STREET_NAMES


def test_random_contact_format():
    pattern = re.compile(r'^.+ \d{4}-\d{4}$')
    for _ in range(50):
        contact = chara_data.random_contact()
        assert pattern.match(contact), contact
        assert contact.split(' ')[0] in chara_data.CONTACT_PREFIXES


def test_format_birth_uses_the_fictional_calendar():
    assert chara_data.format_birth(1042, 7, 19) == '星历 1042.07.19'
    assert chara_data.format_birth('1042', '7', '9') == '星历 1042.07.09'
    # 手填了非数字也不能抛异常
    assert chara_data.format_birth('未知', '?', '?') == '星历 未知.?.?'


def test_origin_roman_lookup():
    origin = chara_data.origins()[0]
    assert chara_data.origin_roman(origin['name']) == '%s · %s' % (origin['roman'].upper(), origin['abbr3'])
    assert chara_data.origin_roman('') == ''
    # 查不到时退化为大写原文，而不是报错
    assert chara_data.origin_roman('某个陌生的世界') == '某个陌生的世界'.upper()


def test_random_card_info_is_self_consistent():
    info = chara_data.random_card_info()
    for key in ('name', 'sex', 'race', 'year', 'month', 'day', 'birth', 'addr',
                'area_code', 'code', 'org', 'origin', 'life'):
        assert info[key] != '', key
    assert info['sex'] in ('男', '女')
    assert info['race'] in chara_data.RACES
    assert info['birth'] == chara_data.format_birth(info['year'], info['month'], info['day'])
    # 角色编号：6 位地区码 + 8 位诞生日期 + 3 位顺序码 + 1 位校验位
    assert info['code'][:6] == info['area_code']
    assert info['code'][6:14] == '%04d%02d%02d' % (info['year'], info['month'], info['day'])
    assert info['code'][17] == chara_code.CardCode.calculate(info['code'][:17])
    assert info['area_code'] in {d['code'] for d in chara_data.all_districts()}
    assert info['org'] in {faction['name'] for faction in chara_data.factions()}
    assert info['origin'] in {origin['name'] for origin in chara_data.origins()}


def test_name_pool_is_fictional_and_well_formed():
    for _ in range(200):
        person = name_utils.random_name()
        assert person['name_xing'] in name_utils.SURNAMES
        assert person['name_ming'] in name_utils.MALE_GIVEN + name_utils.FEMALE_GIVEN
        assert person['name_full'] == person['name_xing'] + person['name_ming']
        assert person['sex'] in (name_utils.FEMALE, name_utils.MALE)
        assert person['sex_text'] == ('女' if person['sex'] == name_utils.FEMALE else '男')
        # 2~4 个字（复姓 + 双字名），卡面 72px 字号放得下
        assert 2 <= len(person['name_full']) <= 4


def test_name_pools_have_no_duplicates():
    for pool in (name_utils.SURNAMES, name_utils.MALE_GIVEN, name_utils.FEMALE_GIVEN):
        assert len(pool) == len(set(pool)), [item for item in pool if pool.count(item) > 1]


@pytest.mark.parametrize('filename', ['json/region.json', 'json/faction.json', 'json/origin.json'])
def test_no_real_world_strings_in_data(filename):
    with open(res_util.get_assets_path(filename), encoding='utf-8') as fp:
        text = fp.read()
    for banned in REAL_WORLD_STRINGS:
        assert banned not in text, '%s 里还有现实信息：%s' % (filename, banned)


def test_no_real_world_strings_in_source():
    """默认值里不能再出现原来那套现实信息"""
    package_dir = os.path.dirname(os.path.abspath(chara_data.__file__))
    for name in os.listdir(package_dir):
        if not name.endswith('.py'):
            continue
        with open(os.path.join(package_dir, name), encoding='utf-8') as fp:
            source = fp.read()
        for banned in REAL_WORLD_STRINGS:
            # chara_code 的注释里会提到“旧默认地区码”，这里只拦真正的数据串
            if banned == '513701' and name == 'chara_code.py':
                continue
            assert banned not in source, '%s 里还有现实信息：%s' % (name, banned)


def test_notice_and_labels_are_fictional():
    assert '身份证' not in card_layout.NOTICE_TEXT
    assert card_layout.CODE_LABEL == '角色编号'
