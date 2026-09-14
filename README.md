# 角色设定卡生成器 · chara-card（PyInstaller 打包分支）

【本工具生成的一切卡片均为虚构设定，仅用于同人创作、跑团与角色扮演】

填入角色设定，选择一张立绘，即可生成二次元「**角色设定卡**」与「**异世界来客证**」，
**正面 / 背面各一张**，彩色与黑白两种都有。

可以选是否自动抠图，自动抠图目前仅支持纯色背景，对自动抠图效果不满意可以手动抠图。

在线抠图地址: (https://burner.bonanza.com/) (https://www.gaoding.com/koutu)

> 本分支的资源目录叫 `raw/`（nuitka 分支叫 `assets/`），文本工具函数在 `chara_card/utils.py`，
> 没有 `custom_utils.py` / `res_util.py` / `face_opencv.py`，因此界面里没有“抠取人脸”选项。
> 卡面版式（1200 × 1676 的 2 倍图）与全部锚点见 nuitka 分支的 `tools/preview/LAYOUT.md`，
> 本分支把同一份坐标表放在 `chara_card/card_layout.py`。

## 两种卡面

| 卡面种类   | 正面标题   | 底图                                          |
|--------|--------|---------------------------------------------|
| 角色设定卡  | 角色设定卡  | `raw/img/card/chara-front.png` / `chara-back.png`  |
| 异世界来客证 | 异世界来客证 | `raw/img/card/isekai-front.png` / `isekai-back.png` |

## 字段一览

| 字段 | 说明 | 示例 |
|---|---|---|
| 角色名 | 卡面主标题，下方附罗马字 | 星野 澪 / HOSHINO MIO |
| 种族 | 人类 / 精灵 / 兽人 / 龙裔… | 精灵 |
| 性别 | 男 / 女 | 女 |
| 诞生历 | 诞生日期，卡面按「星历」绘制 | 星历 1042.07.19 |
| 所属 | 团体 / 制作社团 | 星见学园 美术部 |
| 定居地 | 虚构地区的街区 + 町名 + 门牌 | 月读区 · 银铃町 7 |
| 角色编号 | 18 位，规则见下 | 110101104207193043 |

> 选「异世界来客证」时，输出文件名加 `isekai-` 前缀，避免两次输出互相覆盖。

### 卡面上画了什么

- **正面**：立绘（`LAYOUT.portrait_box`）→ 角色名（`name_pos`）→ 原点罗马字（`roman_pos`）→
  种族 / 性别 / 诞生历 / 所属 / 定居地 五行（`rows`）→ 角色编号（`code_pos`，OCR-B 字体）
  → 页脚双板「制作·社团 / 企划期间」（`footer_boxes`）→ 底部小字免责说明（`notice_center`）
- **背面**：制作·社团（= 所属）/ 企划期间 / 联络印记（随机，如 `星语 4821-0937`）三行（`back_texts`）

### 角色编号语义

```
6 位地区码 + 8 位诞生日期 + 3 位顺序码（奇数男 / 偶数女）+ 1 位校验位
```

- 校验位沿用原来的**加权模 11 算法**（`CardCode.__Wi` / `__Ti` 与取模方式一字未改）
- 6 位地区码从虚构世界观数据 `raw/json/region.json` 里随机取一个街区（三级节点），
  例如 `110101` 月读区；地区码全部取自虚构世界观数据，不含任何现实行政区划

## 直接下载程序




## 运行效果图

- 生成结果示例（角色设定卡 / 异世界来客证 的正面与背面，同一份设定数据渲染）

<img src="docs/images/example_cards.png" width="90%" alt="生成的卡片示例（角色设定卡 / 异世界来客证，正面与背面）" align="center" />


## 更新记录:

- 自动改变头像大小
- 自动从纯色背景中抠图
- 随机生成角色信息（角色名、诞生日期、角色编号、所属、定居地）
- 固定依赖版本(防止高版本不兼容)
- 生成图片时显示处理弹窗

## 本次改造：二次元卡片（角色设定卡 / 异世界来客证）

与 nuitka 分支同步的改造：改成“生成二次元角色设定卡 / 异世界来客证”，
**正反面各一张、彩色 + 黑白共 4 个输出**，A4 2480 × 3508 的单张版式作废。

### 模块

| 原来 | 现在 | 说明 |
|---|---|---|
| `chara_card/id_card_gui.py` | `chara_card/chara_gui.py` | 界面 + 卡面/卡背绘制；类名 `IDGen` → `CardGen`，入口函数 `build_id_card()` → `build_card()` |
| `chara_card/id_card_utils.py` | `chara_card/chara_code.py` | 角色编号与企划期间；类名 `IdentityCard` → `CardCode`（**算法未改**） |
| — | `chara_card/card_layout.py` | 版式坐标 `LAYOUT` / 配色 `THEMES` |
| — | `chara_card/chara_data.py` | 虚构世界观数据读取与随机设定生成 |

### 数据与默认值

- 新增数据（已生成好，本次未改动）：`raw/json/region.json`（大陆 / 都市 / 街区三级）、
  `raw/json/faction.json`（30 个团体）、`raw/json/origin.json`（30 个异世界 / 国度）
- 随机默认值全部换成虚构内容，**不再出现任何现实地名、机构名或行政区划代码**：
  - 定居地：随机街区 + 内置二次元町名 + 门牌，如 `月读区 · 银铃町 7`
  - 所属：`faction.json` 里随机一个团体；原点：`origin.json` 里随机一个异世界（卡面副行画成 `ERNIA · ERN`）
  - 联络印记：随机，如 `星语 4821-0937`；诞生年：星历 1000 ~ 1100
  - 企划期间：仍按“当前日期 ± 10 年”生成（沿用既有修复）
- `name_utils.random_name()` **接口未变**，姓名库整库换成二次元 / 古风向中文名

### 绘制

- 底图只画框 / 底色 / 装饰 / 行标签，**文字与立绘全部由程序按 `LAYOUT` 绘制**
- 立绘窗 `portrait_box` 内缩 12px（`PORTRAIT_INSET`）后再贴立绘，并做圆角蒙版回填，
  避免方角立绘糊掉模板画好的金框与青色内圈
- 长文本自动处理：`fit_font()` 按可用宽度缩字号，`wrap_text()` 按像素宽度折行
- 自动抠图（`change_background`，纯色背景去背）逻辑与既有修复保持原样

### 测试

`pytest.ini` 指定 `pythonpath = .`，直接 `pytest` 即可；覆盖：

- `tests/test_chara_code.py`：校验位算法对照、默认地区码来自虚构数据
- `tests/test_chara_data.py`：三级地区结构、定居地 / 联络印记格式、角色编号自洽、
  姓名库完整性与**现实信息扫描**（源码与 json 里都不允许再出现现实地名 / 机构名 / 行政区划代码）
- `tests/test_layout.py`：卡面尺寸、底图存在、立绘区落在立绘窗内、免责文案与字段标签
  （本分支没有 `tools/`，与模板生成脚本逐项比对的两个用例会自动跳过）
- `tests/test_render.py`：正反面尺寸、立绘合成、立绘窗描边保护、**逐块检查每个版式锚点真的画上了字**、
  4 个输出文件名、界面字段名（直接读源码，不弹窗）

## 本次同步的修复（与 nuitka 分支保持一致）

- 修复企划期间按 365 天 ×10 计算导致的日期漂移（现为整 10 年，且注释与函数名一致）
- 抠图合成改用 numpy 布尔掩码，去掉 33 万次 Python 层循环；并增加越界保护
- 生成结果弹窗显示绝对路径，避免打包后找不到输出文件
- 修复 `utils.get_base_path()` 开发环境下依赖当前工作目录的问题
- 生成时改用带 traceback 的异常处理，出错会弹窗而不是静默失败
- 子线程改用 `threading.Thread(..., daemon=True)`（`setDaemon()` 在 3.10+ 已废弃）
- 选择头像时增加文件类型过滤
- 抽出纯函数 `build_id_card()`，便于脱离界面测试

## 本次现代化（Python 3.10+ / 当前依赖）

- 软件环境与 `requirements.txt` 更新为当前版本：`numpy>=1.26`、`pillow>=10.0`、
  `opencv-python>=4.8`、`pyinstaller>=6.0`、`pytest>=8.0`
- 移除未使用的 `imageio` 依赖
- `main.spec` 适配 PyInstaller 6.x：去掉已删除的 `win_no_prefer_redirects` /
  `win_private_assemblies` / `cipher`，以及 COLLECT 的 `a.zipfiles`
- 新增 `tests/` 与 `pytest.ini`，`pytest` 直接可跑

## 软件环境
- python 3.10+（实测 3.12 / 3.14）
- numpy / pillow / opencv（当前版本即可）

## 源码安装

```
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
python main.py
```

## 运行测试

```
pytest
```

## 打包程序

- 安装pyinstaller

`pip install pyinstaller`

> 卡面底图、字体、世界观 json 都在 `raw/` 下，`main.spec` 已经 `datas=[('raw', 'raw')]`，
> 新增的 `raw/img/card/*.png` 与 `raw/json/*.json` 会被自动带上，无需改 spec。

- Mac打包(打包成Mac app)

方法一(使用venv模式需要手动指定paths)： 

`pyinstaller -i raw/img/ico.icns --windowed --clean --noconfirm --onefile --add-data ./raw:./raw --paths /Users/chao/PycharmProjects/chara_card/venv/lib/python3.7/site-packages main.py`

方法二(通过pathex指定依赖模块路径)：

`pyinstaller main.spec`


- Windows打包

`pyinstaller -i raw/img/ico.ico --windowed --clean --noconfirm --onefile --add-data "raw;raw" main.py`

- Windows打包(控制台输出日志)

`pyinstaller -i raw/img/ico.ico -c --clean --noconfirm --onefile --add-data "raw;raw" main.py`

## 卡面版式（替代原来的“参照标准”）

卡面改为 1200 × 1676（2 倍图）的二次元卡牌版式：

- **正面**：顶部徽记 + 标题「角色设定卡 / 异世界来客证」+ 英文副题；左侧信息列
  （角色名 72px、原点罗马字 30px、五行 42/40px）；右侧圆角立绘窗 444 × 972；
  下方编号条（标签 + OCR-B 字体的 18 位角色编号）；页脚双板；底部免责小字 22px
- **背面**：居中徽记 + 说明板三行（制作·社团 52px / 企划期间 44px / 联络印记 40px）+ 英文副题
- 字体：正文与标签用 `hei.ttf`，诞生历用 `fzhei.ttf`，角色编号用 `ocrb10bt.ttf`（OCR-B 10 BT）

完整坐标表见 `chara_card/card_layout.py`（nuitka 分支另有一份
`tools/preview/LAYOUT.md`，并由该分支的 `tests/test_layout.py` 保证两者一致）。


## 版本与发布

- 版本序列用 **Q1、Q2、Q3…** 表示（Q = 季度批次），只改一处：
  `chara_card/card_layout.py` 里的 `RELEASE_LABEL`，界面标题会自动变成「角色设定卡生成器 · Q2」。
- 打包命令（在本仓库根目录执行，需先装好打包工具）：

```shell
# Nuitka（推荐，体积小、启动快）
pip install -e ".[build]"
python -m nuitka --standalone --onefile --assume-yes-for-downloads ^
  --windows-console-mode=attach --include-data-dir=assets=assets ^
  --windows-icon-from-ico=assets/img/logo.ico ^
  --noinclude-dlls=cv2/opencv_videoio_*.dll --noinclude-dlls=cv2/opencv_ffmpeg*.dll ^
  --include-module=cv2 --enable-plugin=tk-inter ^
  --output-dir=build/release --output-filename=main-release.exe main.py

# PyInstaller（本目录不含此方案，见 chara-card-pyinstaller）
pyinstaller --windowed --clean --noconfirm --onefile -i raw/img/logo.ico --add-data "raw;raw" main.py
```

- 本次 Q1 的产物（Windows x64）：

| 产物 | 大小 | 说明 |
|---|---|---|
| `chara-card-Q1-win64-nuitka.exe` | 49.4 MB | Nuitka onefile，带控制台便于排错 |
| `chara-card-Q1-win64-pyinstaller.exe` | 78.8 MB | PyInstaller onefile（来自 chara-card-pyinstaller） |

- 运行界面标题：`角色设定卡生成器 · Q1`；输出 4 张图：卡面/卡背 × 彩色/黑白，均为 1200 × 1676。

## 来源与致谢

本项目由 `bzsome/idcard_generator` 改造而来：全部设定改为虚构世界观，生成二次元**角色设定卡**与**异世界来客证**，
并替换全部文案、数据与卡面素材（卡面、虚构世界观数据、二次元姓名库、测试均为本仓库新增）。

- 上游项目：https://github.com/bzsome/idcard_generator
- 配套的 Tauri 版：https://github.com/Adriel-z/chara-card-tauri

> 说明：上游仓库未附带许可证文件（默认保留所有权利）。本仓库目前仅用于学习与同人创作，如需商用请先取得原作者授权。

## 下载与镜像

- **下载（Windows 免安装 exe）**：https://github.com/Adriel-z/chara-card/releases
- **Gitee 镜像**：https://gitee.com/takiet/chara-card
