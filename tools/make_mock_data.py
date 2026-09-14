"""生成虚构世界观数据（替换现实行政区划/国家数据）。

产出：
  region.json   大陆 / 都市 / 街区 三级结构（沿用原 city.json 的 code/name/child/type 结构）
  origin.json   异世界与国度（供「异世界来客证」的“来自”使用）
  faction.json  团体与势力（供「所属」使用）

用法::

    python tools/make_mock_data.py
    python tools/make_mock_data.py --out D:\\other\\assets\\json
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (大陆名, 大陆码, [(都市名, 都市码, [街区名...])...])
REGIONS = [
    ('艾尔尼亚大陆', '11', [
        ('星见市', '01', ['月读区', '苍岚区', '白鹭区', '时计坂']),
        ('空遥市', '02', ['云雀区', '铃兰区', '高塔区']),
    ]),
    ('亚兰德大陆', '12', [
        ('苍梧市', '01', ['青枫区', '墨羽区', '长风区']),
        ('白银市', '02', ['霜华区', '钟楼区', '铁砧区', '旧港区']),
    ]),
    ('诺瓦大陆', '13', [
        ('黎明城', '01', ['晨曦区', '辉光区', '圣钟区']),
        ('暮色城', '02', ['薄暮区', '灯影区', '静水区']),
    ]),
    ('幻海群岛', '14', [
        ('潮汐港', '01', ['白帆区', '珊瑚区', '海雾区']),
        ('珊瑚都', '02', ['浅滩区', '贝壳区', '灯塔区']),
    ]),
    ('机械域', '15', [
        ('齿轮城', '01', ['蒸汽区', '黄铜区', '活塞区']),
        ('数据塔', '02', ['上层区', '中层区', '下层区', '灰色区']),
    ]),
    ('龙脊山脉', '16', [
        ('云顶关', '01', ['龙骨坡', '风啸台', '雪线营']),
        ('焰心城', '02', ['熔炉区', '赤岩区', '灰烬区']),
    ]),
]

# (世界/国度名, 罗马字, 二字码, 三字码, 三位数字码)
ORIGINS = [
    ('艾尔尼亚', 'Ernia', 'ER', 'ERN', 101),
    ('亚兰德', 'Aland', 'AL', 'ALD', 102),
    ('诺瓦提斯', 'Novatis', 'NV', 'NVT', 103),
    ('幻海诸岛', 'Phantsea', 'PH', 'PHS', 104),
    ('机械域', 'Mechania', 'MC', 'MCN', 105),
    ('龙脊山脉', 'Dragspine', 'DG', 'DGS', 106),
    ('永夜之森', 'Nocturn Forest', 'NF', 'NCF', 107),
    ('浮空学院都市', 'Skyhold', 'SK', 'SKH', 108),
    ('深渊回廊', 'Abyss Corridor', 'AB', 'ABS', 109),
    ('镜界', 'Mirroria', 'MR', 'MRA', 110),
    ('时之沙海', 'Sandglass', 'SG', 'SGS', 111),
    ('白银圣国', 'Argentia', 'AG', 'AGT', 112),
    ('红莲帝国', 'Ignisia', 'IG', 'IGN', 113),
    ('翡翠联邦', 'Emeraldia', 'EM', 'EMD', 114),
    ('苍蓝公国', 'Azurea', 'AZ', 'AZR', 115),
    ('黑铁同盟', 'Ferrum', 'FR', 'FRM', 116),
    ('雪原诸部', 'Snowmark', 'SM', 'SMK', 117),
    ('雾隐山国', 'Kirigakure', 'KG', 'KGK', 118),
    ('星屑群岛', 'Stardust Isles', 'SD', 'SDS', 119),
    ('万书之城', 'Bibliopolis', 'BP', 'BPP', 120),
    ('炼金共和国', 'Alchemia', 'AC', 'ACM', 121),
    ('灵峰修道国', 'Spiritpeak', 'SP', 'SPK', 122),
    ('亡者之谷', 'Necrovalley', 'NC', 'NCV', 123),
    ('花之都', 'Florence', 'FL', 'FLO', 124),
    ('蒸汽海岸', 'Steamcoast', 'SC', 'SCT', 125),
    ('月面都市', 'Lunaport', 'LP', 'LPT', 126),
    ('雷云要塞', 'Thunderhold', 'TH', 'THD', 127),
    ('静语森林', 'Whisperwood', 'WW', 'WWD', 128),
    ('赤砂王国', 'Redune', 'RD', 'RDN', 129),
    ('白鲸海域', 'Whitewhale', 'WW2', 'WWH', 130),
]

# (团体名, 类别)
FACTIONS = [
    ('星见学园 美术部', '学园'), ('星见学园 天文部', '学园'), ('苍梧学院 骑士科', '学园'),
    ('银月公会 第七支部', '公会'), ('白鸦情报局', '组织'), ('苍蓝骑士团 第三远征队', '骑士团'),
    ('七曜魔法学院', '学园'), ('机械都市委员会', '机构'), ('风花旅团', '旅团'),
    ('深绿药草园', '商会'), ('钟楼图书馆', '机构'), ('黑猫商会', '商会'),
    ('黎明教会', '教会'), ('虚数研究所', '机构'), ('铁蔷薇佣兵团', '佣兵'),
    ('潮汐歌剧院', '剧团'), ('夜空列车组', '旅团'), ('风信子茶馆', '商会'),
    ('琥珀工房', '工房'), ('雾隐忍者众', '组织'), ('红莲武术馆', '武馆'),
    ('雪原猎团', '旅团'), ('琉璃工房', '工房'), ('时计塔结社', '结社'),
    ('白鲸商队', '商会'), ('无名剧团', '剧团'), ('龙脊守林队', '组织'),
    ('幻海灯塔局', '机构'), ('数据塔管理局', '机构'), ('自由学者联盟', '结社'),
]


def build_region():
    provinces = []
    for p_name, p_code, cities in REGIONS:
        city_nodes = []
        for c_name, c_code, districts in cities:
            child = []
            for i, d_name in enumerate(districts, start=1):
                child.append({
                    'code': p_code + c_code + '%02d' % i,
                    'parentCode': p_code + c_code + '00',
                    'name': d_name,
                    'fullName': c_name + d_name,
                    'type': 3,
                })
            city_nodes.append({
                'code': p_code + c_code + '00',
                'parentCode': p_code + '0000',
                'name': c_name,
                'fullName': p_name + c_name,
                'type': 2,
                'child': child,
            })
        provinces.append({
            'code': p_code + '0000',
            'name': p_name,
            'fullName': p_name,
            'type': 1,
            'child': city_nodes,
        })
    return provinces


def build_origin():
    return [
        {
            'name': name,
            'roman': roman,
            'abbr2': abbr2,
            'abbr3': abbr3,
            'code3': code3,
        }
        for name, roman, abbr2, abbr3, code3 in ORIGINS
    ]


def build_faction():
    return [{'name': name, 'type': kind} for name, kind in FACTIONS]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', action='append', default=[])
    args = parser.parse_args()

    out_dirs = [os.path.join(ROOT, 'assets', 'json')] + [os.path.abspath(p) for p in args.out]
    payloads = {
        'region.json': build_region(),
        'origin.json': build_origin(),
        'faction.json': build_faction(),
    }

    for out_dir in out_dirs:
        os.makedirs(out_dir, exist_ok=True)
        for name, data in payloads.items():
            path = os.path.join(out_dir, name)
            with open(path, 'w', encoding='utf-8') as fp:
                json.dump(data, fp, ensure_ascii=False, indent='\t')
            print('写出 %s  (%d 条)' % (path, len(data)))

    # 汇总统计，便于核对
    total = 0

    def walk(nodes):
        nonlocal total
        for node in nodes:
            total += 1
            walk(node.get('child') or [])

    walk(payloads['region.json'])
    print('地区节点合计 %d（大陆 %d / 都市 %d / 街区 %d）' % (
        total,
        len(REGIONS),
        sum(len(c) for _, _, c in REGIONS),
        total - len(REGIONS) - sum(len(c) for _, _, c in REGIONS),
    ))


if __name__ == '__main__':
    sys.exit(main())
