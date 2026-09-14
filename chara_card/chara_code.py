"""角色编号与企划期间相关工具。

角色编号语义
------------
::

    6 位地区码 + 8 位诞生日期 + 3 位顺序码（奇数男 / 偶数女）+ 1 位校验位

* 校验位沿用原来的加权模 11 算法（``__Wi`` / ``__Ti`` 两个表与取模方式一字未改），
  只换了名字与注释口径：它算的是“角色编号”，不再是公民身份号码。
* 地区码取自虚构世界观 ``assets/json/region.json`` 里的街区（三级节点），
  例如 ``110101`` 月读区；前 6 位不再使用任何现实行政区划代码。
* 8 位诞生日期即卡面上的“诞生历”；3 位顺序码沿用原实现（0~999），
  奇数男 / 偶数女的奇偶语义保留在编号规则里。

**算法规格未做任何修改**，唯一的改动是“默认地区码”从现实的 ``513701``
换成了虚构数据里随机的一个街区。
"""
import calendar
import datetime
import random

from chara_card import chara_data


class CardCode:
    """加权模 11 校验位（算法与原 ``IdentityCard`` 完全一致）"""

    __Wi = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
    __Ti = ['1', '0', 'x', '9', '8', '7', '6', '5', '4', '3', '2']

    @staticmethod
    def check(code):
        """前 17 位是否合法（长度校验，与原实现一致）"""
        return len(code) == 17

    @staticmethod
    def calculate(code):
        """由前 17 位算出第 18 位校验位"""
        sum_value = 0
        for i in range(17):
            sum_value += int(code[i]) * CardCode.__Wi[i]
        return CardCode.__Ti[sum_value % 11]


def random_area_code():
    """随机取一个虚构街区的 6 位地区码（角色编号前 6 位）"""
    return chara_data.random_area_code()


def random_card_no(prefix='', year='', month='', day=''):
    """随机生成角色编号。

    :param prefix: 6 位地区码；不足 6 位时从 region.json 里随机取一个街区
    :param year/month/day: 诞生日期，缺省时随机
    """
    if len(str(prefix)) < 6:
        prefix = random_area_code()
    else:
        prefix = str(prefix)[0:6]

    if len(str(year)) > 0:
        year = str(year).zfill(4)
    else:
        year = str(random.randint(1000, 1100))

    if len(str(month)) > 0:
        month = str(month)[0:2].zfill(2)
    else:
        month = str(random.randint(1, 12)).zfill(2)

    if len(str(day)) > 0:
        day = str(day).zfill(2)
    else:
        day = str(random.randint(1, 28)).zfill(2)

    rand_int = random.randint(0, 999)
    rand_value = str(rand_int).zfill(3)

    card_17 = prefix + year + month + day + rand_value
    vi_code = CardCode.calculate(card_17)
    return card_17 + vi_code


def random_day(year=1000, month=2):
    """随机取该月内的一个合法日期"""
    month_range = calendar.monthrange(year, month)
    return random.randint(1, month_range[1])


def _shift_years(years):
    """按“年”偏移当前时间。

    不能用 timedelta(days=365*10)：这中间会跨过闰年，
    算出来的日期会比 10 年整少两天，印在卡上就是
    “2016.09.16-2036.09.11”这种看起来对不上的企划期间。
    """
    now = datetime.datetime.now()
    try:
        return now.replace(year=now.year + years)
    except ValueError:
        # 2 月 29 日：目标年份没有这一天
        return now.replace(year=now.year + years, day=28)


# 企划期间起始日（当前日期往前 10 年）
def get_start_time():
    return _shift_years(-10).strftime("%Y.%m.%d")


# 企划期间结束日（当前日期往后 10 年）
def get_expire_time():
    return _shift_years(10).strftime("%Y.%m.%d")


def random_life():
    """随机企划期间：``2016.09.11-2036.09.11``"""
    return '%s-%s' % (get_start_time(), get_expire_time())
