# 二次元卡片生成器 idcard_generator

【本工具生成的一切卡片均为虚构设定，仅用于同人创作、跑团与角色扮演，与现实中的任何证件无关】

填入角色设定，选择一张立绘，即可生成二次元「**角色设定卡**」与「**异世界来客证**」，
**正面 / 背面各一张**，彩色与黑白两种都有。

可以选是否自动抠图，自动抠图目前仅支持纯色背景，对自动抠图效果不满意可以手动抠图。

在线抠图地址: (https://burner.bonanza.com/) (https://www.gaoding.com/koutu)

> 版式（1200 × 1676 的 2 倍图）与全部锚点见 [`tools/preview/LAYOUT.md`](tools/preview/LAYOUT.md)，
> 底图由 [`tools/make_card_templates.py`](tools/make_card_templates.py) 生成。

## 两种卡面

| 卡面种类   | 正面标题      | 底图                                          |
|--------|-----------|---------------------------------------------|
| 角色设定卡  | 角色设定卡     | `assets/img/card/chara-front.png` / `chara-back.png`  |
| 异世界来客证 | 异世界来客证    | `assets/img/card/isekai-front.png` / `isekai-back.png` |

## 字段与文案对照

| 原来的字段 / 文案      | 现在的字段 / 文案 |
|-----------------|------------|
| 姓名              | 角色名        |
| 民族              | 种族         |
| 出生年 / 月 / 日      | 诞生年 / 月 / 日（卡面按“诞生历”绘制，如 `星历 1042.07.19`） |
| 住址              | 定居地        |
| 公民身份号码 / 证件号码   | 角色编号       |
| 签发机关            | 所属（团体 / 制作社团） |
| 有效期限            | 企划期间       |
| 身份证图片生成器（窗口标题）  | 角色设定卡生成器   |
| out-color.png / out-bw.png | 卡面 / 卡背各一张：`chara-front-color.png`、`chara-front-bw.png`、`chara-back-color.png`、`chara-back-bw.png` |
| 仅做研究使用，请遵守当地法律法规 | 本工具生成的一切卡片均为虚构设定，仅用于同人创作、跑团与角色扮演，与现实中的任何证件无关 |

（选「异世界来客证」时，输出文件名前缀换成 `isekai-`）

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
- 6 位地区码从虚构世界观数据 `assets/json/region.json` 里随机取一个街区（三级节点），
  例如 `110101` 月读区；**不再使用 `513701` 这类现实行政区划代码**

## 程序下载

角色设定卡生成器 Windows 版： [idcard_generator_win64.exe](https://github.com/bzsome/chara_card/releases/download/v1.1.0/idcard_generator_win64_1.1.0.exe)

角色设定卡生成器 Macos 版：[idcard_generator_macos.zip](https://github.com/bzsome/chara_card/releases/download/v1.1.0/idcard_generator_macos_1.1.0.zip)

注意：macos 版本启动大约需要时间 70s，测试支持系统 Macos 11

### 功能说明

自动抠图：勾选后移除背景色，会保留所有立绘内容。不勾选则直接将原图片嵌入

抠取人脸：只扣取大头像。不勾选则只保留立绘 或 直接原图片嵌入

### 运行效果图

- 生成结果示例（角色设定卡 / 异世界来客证 的正面与背面，同一份设定数据渲染）

<img src="docs/images/example_cards.png" width="90%" alt="生成的卡片示例（角色设定卡 / 异世界来客证，正面与背面）" align="center" />

### 更新记录

- 自动改变头像大小

- 自动从纯色背景中抠图

- 随机生成角色信息（角色名、诞生日期、角色编号、所属、定居地）

- 固定依赖版本(防止高版本不兼容)

- 生成图片时显示处理弹窗

- 自动从图片中扣取人脸

### 待解决问题

- ~~分割成两张图片：正面和反面~~（本次改造已完成：正面 / 背面各输出一张）

## 本次改造：二次元卡片（角色设定卡 / 异世界来客证）

本次把项目从“生成身份证”改造成“生成二次元角色设定卡 / 异世界来客证”，
**正反面各一张、彩色 + 黑白共 4 个输出**，A4 2480 × 3508 的单张版式作废。

### 模块

| 原来 | 现在 | 说明 |
|---|---|---|
| `chara_card/id_card_gui.py` | `chara_card/chara_gui.py` | 界面 + 卡面/卡背绘制；类名 `IDGen` → `CardGen`，入口函数 `build_id_card()` → `build_card()` |
| `chara_card/id_card_utils.py` | `chara_card/chara_code.py` | 角色编号与企划期间；类名 `IdentityCard` → `CardCode`（**算法未改**） |
| — | `chara_card/card_layout.py` | 版式坐标 `LAYOUT` / 配色 `THEMES`（与 `tools/make_card_templates.py` 一致，有测试逐项比对） |
| — | `chara_card/chara_data.py` | 虚构世界观数据读取与随机设定生成 |

### 数据与默认值

- 新增数据（已生成好，本次未改动）：`assets/json/region.json`（大陆 / 都市 / 街区三级）、
  `assets/json/faction.json`（30 个团体）、`assets/json/origin.json`（30 个异世界 / 国度）
- 随机默认值全部换成虚构内容，**不再出现“四川省成都市武侯区益州大道中段722号复城国际”
  “四川省成都市锦江分局”“513701”这类现实信息**：
  - 定居地：`region.json` 里随机一个街区 + 内置二次元町名 + 门牌，如 `月读区 · 银铃町 7`
    （町名表 `chara_data.STREET_NAMES`，与 `faction.json` 里的团体名不重复）
  - 所属：`faction.json` 里随机一个团体
  - 原点：`origin.json` 里随机一个异世界，卡面副行画成 `ERNIA · ERN`
  - 联络印记：随机，如 `星语 4821-0937`
  - 诞生年：星历 1000 ~ 1100；企划期间仍按“当前日期 ± 10 年”生成（沿用既有修复）
- `name_utils.random_name()` **接口未变**，姓名库整库换成二次元 / 古风向中文名
  （只收常用汉字，避开 `fzhei.ttf` 缺字的日文专用汉字；姓氏含复姓，名字 1~2 字）

### 绘制

- 底图只画框 / 底色 / 装饰 / 行标签，**文字与立绘全部由程序按 `LAYOUT` 绘制**
- 立绘窗 `portrait_box` 会**内缩 12px**（`PORTRAIT_INSET`）后再贴立绘，
  并做圆角蒙版回填，避免方角立绘糊掉模板画好的金框与青色内圈
- 长文本自动处理：`fit_font()` 按可用宽度缩字号（页脚「企划期间」等），
  `wrap_text()` 按像素宽度折行（定居地最多 2 行，超出加省略号）
- 头像处理逻辑保持原样：自动抠图（`change_background`，纯色背景去背）与
  勾选「抠取人脸」（YuNet）；**抠图失败回退原图并提示**的既有修复未动

### 测试

- `tests/test_chara_code.py`（原 `test_id_card_utils.py`）：校验位算法对照、默认地区码来自虚构数据
- `tests/test_chara_data.py`：三级地区结构、定居地 / 联络印记格式、角色编号自洽、
  姓名库完整性与**现实信息扫描**（源码与 json 里都不允许再出现四川 / 成都 / 锦江 / 公安局 / 513701）
- `tests/test_layout.py`：运行时 `card_layout.LAYOUT` / `THEMES` 与 `tools/make_card_templates.py` 逐项比对
- `tests/test_render.py`：正反面尺寸、立绘合成、立绘窗描边保护、**逐块检查每个版式锚点真的画上了字**、
  4 个输出文件名、界面字段名（直接读源码，不弹窗）

## 本次修复

- 修复 `id_card_gui.py` 导入不存在的 `idcard_generator.utils` 导致的启动即崩溃
  （`utils.py` 已改名为 `custom_utils.py`，导入与调用点一并更正）
- 修复勾选“抠取人脸”但未检测到人脸时会去打开上一次运行残留的 `out-face.png`
- 修复有效期限按 365 天 ×10 计算导致的日期漂移（现为整 10 年）
- 抠图合成改用 numpy 布尔掩码，去掉 33 万次 Python 层循环
- 生成结果改为显示绝对路径，避免打包后找不到输出文件
- 修复 `res_util` 开发环境下依赖当前工作目录的问题
- 移除 `pyproject.toml` 中指向不存在函数 `main:main` 的 `olmes` 命令行入口
- 抽出纯函数 `build_id_card()`，便于脱离界面测试与复用

## 本次清理

- 删除 `.pip/`（内含 29MB 的 `opencv_python_headless-4.0.1.24-cp37-*.whl`，只适用于 Python 3.7）
- 删除调试用的 `key_listen.py`（按键监听 + 打印解释器信息）及其在界面上的绑定、`res_util.print_sys_info()`
- 删除与 `tests/` 重复的手工脚本 `id_card_utils_test.py`
- 删除界面里从未被调用的死函数 `paste()`

## 本次现代化（Python 3.10+ / 当前依赖）

- `requires-python` 从 `>=3.7,<3.8` 提升到 `>=3.10`，依赖改为当前版本：
  `numpy>=1.26`、`pillow>=10.0`、`opencv-python-headless>=4.8`
- Nuitka 从运行时依赖移到 `[project.optional-dependencies] build`（它只是打包工具）
- 新增 `[project.optional-dependencies] test`（pytest）与 `tests/` 测试目录，`pytest` 直接可跑
- **人脸检测改用 `cv2.FaceDetectorYN`（YuNet）**：旧的 Haar 级联
  `cv2.CascadeClassifier` + `cv2/data/haarcascade_*.xml` 在新版 opencv 里已经消失
  （OpenCV 5 直接移除了 `CascadeClassifier`），模型改为随项目分发
- 模型文件 `assets/models/face_detection_yunet_2023mar.onnx`
  取自 [opencv_zoo](https://github.com/opencv/opencv_zoo)（Apache-2.0 / MIT），随 assets 一起打包
- 打包脚本去掉 `--include-data-dir=".venv/Lib/site-packages/cv2/data=cv2/data"`
  与 `--include-module=cv2.cv2`（新版 opencv 里两者都不存在）

## 编译开发

- python版本 3.10+（实测 3.12.14；依赖 numpy / pillow / opencv-python-headless 均为当前版本）
- 打包体积随 opencv 版本变化，不再锁定 4.0.1.24

### 依赖安装

```shell
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
# 运行依赖 + 测试依赖（也可用 uv / pipx 等现代工具）
pip install -e ".[test]"
# 打包工具
pip install -e ".[build]"
```

### 运行测试

```shell
pytest
```

覆盖内容：角色编号校验位与编号结构、企划期间、折行 / 缩字号工具、卡面版式与模板生成脚本一致性、
虚构数据（地区三级结构 / 定居地 / 联络印记 / 姓名库）、正反面合成（自动抠图 / 直接粘贴 /
人脸抠取失败回退 / 越界保护 / 与原逐像素循环结果一致 / 每个锚点都真的画了字）。

### PyCharm

控制台直接执行即可

```
pip install -e ".[test]"
```

### 打包程序

| 打包方式              | 打包命令                       |
|-------------------|----------------------------|
| build-dev.bat     | 开始打包，快速测试打包功能是否正常，不打包成单个文件 |
| build-test.bat    | 测试打包，基本与release一致，不进行upx压缩 |
| build-release.bat | 发布打包，用于发布                  |

> 卡面底图、字体、人脸模型都在 `assets/` 下，打包脚本已经 `--include-data-dir="assets=assets"`，
> 新增的 `assets/img/card/*.png` 与 `assets/json/*.json` 会被自动带上，无需改打包脚本。

### 打包性能对比

> 下表是旧版本（opencv 4.0.1.24 + Python 3.7）的实测数据，现代化后 opencv 版本更新，体积会变大。

| 打包方式         | 打包命令                                         | 压缩方式               | 文件大小     | 启动+旋转时间 |
|--------------|----------------------------------------------|--------------------|----------|---------|
| release      | --onefile(禁用UPX)                             | Nuitka 自带 zstd 压缩	 | 52,393KB | 2s+4s   |
| release-upx  | --onefile + --upx                            | 双重压缩		             | 52,393KB | 2s+4s   |
| release-upxn | --onefile + --upx + --onefile-no-compression | UPX 单次压缩           | 48,451KB | 7s+0s   |

## 问题记录

### 打包获取不到资源

Nuitka 通常不暴露 sys._MEIPASS，用 os.path.dirname(__file__) 处理兼容性更好。

- 最终解决方案

```pycon
if hasattr(os, '__builtins__'):
    if '__nuitka_binary_dir' in os.__builtins__:
        return os.__builtins__['__nuitka_binary_dir']
```

### --mode='x' is specified

警告信息：Using module mode specific option '--no-pyi-x' has no effect when neither '--mode=module' or --mode='package'
is specified.

解决方案：--standalone 模式时默认不生成pyi文件，所以有此参数时不需要-no-pyi参数

### 打包文件过大

旧方案：降低opencv-python版本为4.0.1.24（该版本已不再使用，现代化后改用当前版本 opencv）

## 卡面版式（替代原来的“参照标准”）

卡面不再是身份证版式，改为 1200 × 1676（2 倍图，600 × 838 的 Tauri canvas 绘制时统一 × 0.5）的
二次元卡牌版式：

- **正面**：顶部徽记 + 标题「角色设定卡 / 异世界来客证」+ 英文副题；左侧信息列
  （角色名 72px、原点罗马字 30px、五行 42/40px）；右侧圆角立绘窗 444 × 972；
  下方编号条（标签 + OCR-B 字体的 18 位角色编号）；页脚双板；底部免责小字 22px
- **背面**：居中徽记 + 说明板三行（制作·社团 52px / 企划期间 44px / 联络印记 40px）+ 英文副题
- 字体：正文与标签用 `hei.ttf`，诞生历用 `fzhei.ttf`，角色编号用 `ocrb10bt.ttf`（OCR-B 10 BT）

完整坐标表见 [`tools/preview/LAYOUT.md`](tools/preview/LAYOUT.md)，
`chara_card/card_layout.py` 里保留了同一份数据，并由 `tests/test_layout.py` 保证两者一致。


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

本项目由 `bzsome/idcard_generator` 改造而来：去掉现实证件相关设定，改为生成二次元**角色设定卡**与**异世界来客证**，
并替换全部文案、数据与卡面素材（卡面、虚构世界观数据、二次元姓名库、测试均为本仓库新增）。

- 上游项目：https://github.com/bzsome/idcard_generator
- 配套的 Tauri 版：https://github.com/Adriel-z/chara-card-tauri

> 说明：上游仓库未附带许可证文件（默认保留所有权利）。本仓库目前仅用于学习与同人创作，如需商用请先取得原作者授权。

## 下载与镜像

- **下载（Windows 免安装 exe）**：https://github.com/Adriel-z/chara-card/releases
- **Gitee 镜像**：https://gitee.com/takiet/chara-card
