# -*- coding: utf-8 -*-
"""HandleSet 空标题/空编号崩溃路径的回归测试。"""
import unittest
from unittest import mock

from modules.ModuleHandleSet import HandleSet
from modules.ModuleRunThread import GetActiveWindowThread


class _TestControl:
    def __init__(self, value):
        self.value = value

    def isChecked(self):
        return bool(self.value)

    def text(self):
        return self.value


class _TestUi:
    process_num_one = _TestControl(True)
    show_handle_title = _TestControl("阴阳师-网易游戏")


class GetHandleNumEmptyInputTests(unittest.TestCase):
    def test_empty_title_and_zero_handle_returns_falsy(self):
        # 单开模式未选择窗体时，全局鼠标点击监听会以 ("", 0) 构造 HandleSet；
        # 修复前此处对 None 做正则匹配抛 TypeError，导致 PyQt5 槽内异常崩溃。
        handle_set = HandleSet("", 0)
        self.assertFalse(handle_set.get_handle_num)

    def test_none_title_treated_as_empty(self):
        handle_set = HandleSet(None, 0)
        self.assertFalse(handle_set.get_handle_num)

    def test_zero_handle_valid_title_still_searches_by_title(self):
        # 标题存在但窗口不存在：不抛错，返回 None
        handle_set = HandleSet("不存在的窗口标题", 0)
        self.assertIsNone(handle_set.get_handle_num)


class GetActiveWindowThreadTests(unittest.TestCase):
    def test_startup_lookup_keeps_configured_title_when_not_found(self):
        thread = GetActiveWindowThread(_TestUi(), preserve_on_failure=True)
        emitted = []
        thread.active_window_signal.connect(emitted.append)
        with mock.patch.object(
            HandleSet, "get_active_window", return_value=(None, None)
        ):
            thread.run()

        self.assertEqual(emitted, [])

    def test_manual_lookup_keeps_not_found_feedback(self):
        thread = GetActiveWindowThread(_TestUi())
        emitted = []
        thread.active_window_signal.connect(emitted.append)
        with mock.patch.object(
            HandleSet, "get_active_window", return_value=(None, None)
        ):
            thread.run()

        self.assertEqual(emitted, ["未找到窗口"])


if __name__ == "__main__":
    unittest.main()
