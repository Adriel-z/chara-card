"""角色编号（加权模 11 校验位）与企划期间相关工具函数的测试。

校验位的期望值由本文件独立实现一遍（``expected_check_code``），
用来锁死“算法规格没有被改动”：新代码只是换了名字与默认地区码。
"""
import datetime

import pytest

from chara_card import chara_code, chara_data

WEIGHTED_FACTOR = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
CHECKSUM = ['1', '0', 'x', '9', '8', '7', '6', '5', '4', '3', '2']


def expected_check_code(card_17):
    """独立实现的校验码计算（与生产代码互相对照）"""
    total = sum(int(card_17[i]) * WEIGHTED_FACTOR[i] for i in range(17))
    return CHECKSUM[total % 11]


def test_check_only_accepts_17_digits():
    assert chara_code.CardCode.check('11010110420719304')
    assert not chara_code.CardCode.check('1101011042071930')


@pytest.mark.parametrize('code', [
    '11010110420719304',
    '44030520000229666',
    '12010115001231111',
])
def test_calculate_matches_reference(code):
    assert chara_code.CardCode.calculate(code) == expected_check_code(code)


def test_random_card_no_is_valid_18_digits():
    for _ in range(2000):
        code = chara_code.random_card_no()
        assert len(code) == 18
        assert code.isdigit() or code[17] == 'x'
        assert code[17] == expected_check_code(code[:17])


def test_random_card_no_uses_given_area_and_birthday():
    code = chara_code.random_card_no(prefix='110102', year='1042', month='7', day='19')
    assert code.startswith('110102')
    assert code[6:14] == '10420719'


def test_random_card_no_falls_back_to_a_fictional_area():
    """默认地区码也必须来自 region.json，不能再用 513701 这类现实代码"""
    valid = {district['code'] for district in chara_data.all_districts()}
    for _ in range(50):
        code = chara_code.random_card_no(prefix='12')
        assert code[:6] in valid
        assert code[:6] != '513701'


def test_random_area_code_is_six_digits():
    for _ in range(50):
        code = chara_code.random_area_code()
        assert len(code) == 6
        assert code.isdigit()


def test_card_no_layout_is_documented():
    """6 位地区码 + 8 位诞生日期 + 3 位顺序码 + 1 位校验位"""
    code = chara_code.random_card_no(prefix='110101', year='1042', month='7', day='19')
    assert code[:6] == '110101'
    assert code[6:14] == '10420719'
    assert len(code[14:17]) == 3
    assert len(code[17]) == 1


@pytest.mark.parametrize('year, month', [(1040, 2), (1041, 2), (1043, 4), (1044, 2)])
def test_random_day_within_month(year, month):
    import calendar

    max_day = calendar.monthrange(year, month)[1]
    for _ in range(50):
        day = chara_code.random_day(year, month)
        assert 1 <= day <= max_day


def test_life_is_exactly_ten_years():
    """原实现用 timedelta(days=365*10) 会因闰年少两天"""
    today = datetime.datetime.now()
    assert chara_code.get_start_time() == today.replace(year=today.year - 10).strftime('%Y.%m.%d')
    assert chara_code.get_expire_time() == today.replace(year=today.year + 10).strftime('%Y.%m.%d')


def test_life_start_before_expire():
    assert chara_code.get_start_time() < chara_code.get_expire_time()


def test_random_life_is_a_range():
    life = chara_code.random_life()
    start, _, expire = life.partition('-')
    assert start < expire


def test_shift_years_handles_leap_day():
    """2 月 29 日偏移到非闰年时不应抛异常"""
    original = chara_code.datetime.datetime

    class FakeDatetime(original):
        @classmethod
        def now(cls, tz=None):
            return original(2024, 2, 29, 12, 0, 0)

    chara_code.datetime.datetime = FakeDatetime
    try:
        assert chara_code.get_start_time() == '2014.02.28'
        assert chara_code.get_expire_time() == '2034.02.28'
    finally:
        chara_code.datetime.datetime = original
