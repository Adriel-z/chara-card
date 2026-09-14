"""custom_utils（原 utils 模块）的测试。

注：nuitka 分支里该模块名为 custom_utils，
pyinstaller 分支里仍叫 utils，这里同时兼容两种命名。
"""
import pytest

try:
    from chara_card import custom_utils as text_utils
except ImportError:  # pragma: no cover - pyinstaller 分支
    from chara_card import utils as text_utils


def test_get_show_len_counts_chinese_as_two():
    assert text_utils.get_show_len('abc') == 3
    assert text_utils.get_show_len('中文') == 4
    assert text_utils.get_show_len('中a') == 3
    assert text_utils.get_show_len('') == 0


def test_get_show_txt_splits_by_display_width():
    text = '艾尔尼亚大陆 · 星见市月读区 · 银铃町 7 号三楼'
    # 每行按 22 个显示宽度折行，折出来的所有片段拼回去必须等于原文
    lines = []
    start = 0
    while start < text_utils.get_show_len(text):
        lines.append(text_utils.get_show_txt(text, start, start + 22))
        start += 22
    assert len(lines) >= 2
    assert ''.join(lines) == text
    assert all(text_utils.get_show_len(line) <= 22 for line in lines[:-1])


def test_get_show_txt_handles_empty_and_short_text():
    assert text_utils.get_show_txt('', 0, 22) == ''
    assert text_utils.get_show_txt('短', 0, 22) == '短'


def test_open_url_signature_accepts_event():
    """绑定到 tkinter 事件的回调必须能接收 event 参数"""
    import inspect

    assert 'event' in inspect.signature(text_utils.open_url).parameters
