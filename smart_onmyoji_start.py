# -*- coding: utf-8 -*-
# @Link    : https://github.com/aicezam/SmartOnmyoji
# @Version : Python3.7.6
# @MIT License Copyright (c) 2022 ACE

import json
import os
import pathlib
import random
import re
import subprocess
import sys
import threading
from ctypes import windll
from os.path import abspath, dirname
from time import sleep
import urllib.request

import PyQt5.QtCore
from PyQt5 import QtCore
from PyQt5.QtGui import QColor, QIcon, QPixmap, QTextCursor, QKeySequence
from PyQt5.QtWidgets import (
    QMainWindow,
    QApplication,
    QFileDialog,
    QMessageBox,
    QShortcut,
    QColorDialog,
    QTimeEdit,
)
from pynput.mouse import Listener
from win32gui import GetClientRect, GetParent, IsWindow, ScreenToClient, WindowFromPoint

from modules.ModuleGetConfig import ReadConfigFile
from modules.ModuleHandleSet import HandleSet
from modules.ModuleGetTargetInfo import GetTargetPicInfo
from modules.ModuleImageOrderDialog import TemplateManagerDialog
from modules.ModuleRunThread import MatchingThread, GetActiveWindowThread
from modules.ModuleV5MultiOpen import V5MultiOpen, is_32bit_exe
from modules.ui import Ui_MainWindow

now_tag = "v0.43"


class MainWindow(QMainWindow, Ui_MainWindow):
    mouse_click_signal = PyQt5.QtCore.pyqtSignal(int, int)
    update_status_signal = PyQt5.QtCore.pyqtSignal(str)
    multi_open_finished_signal = PyQt5.QtCore.pyqtSignal()

    def __init__(self, ui_info, target_file_name_list):
        QMainWindow.__init__(self)
        Ui_MainWindow.__init__(self)
        self._accent_override = ""
        self._theme_auto_timer = None
        super(MainWindow).__init__()
        self.setupUi(self)  # 继承UI类，下面进行信号与槽的绑定和修改
        self.matching_thread = None
        self.thread_1 = None

        # 使用配置文件参数
        self.connect_mod_value = ui_info[0]
        self.target_path_mode_value = ui_info[1]
        self.handle_title_value = ui_info[2]
        self.click_deviation_value = ui_info[3]
        self.interval_seconds_value = ui_info[4]
        self.loop_min_value = ui_info[5]
        self.img_compress_val_value = ui_info[6]
        self.match_method_value = ui_info[7]
        self.run_mode_value = ui_info[8]
        self.custom_target_path_value = ui_info[9]
        self.process_num_value = ui_info[10]
        self.handle_num_value = ui_info[11]
        self.if_end_value = ui_info[12]
        self.debug_status_value = ui_info[13]
        self.set_priority_status_value = ui_info[14]  
        self.interval_seconds_value_max = ui_info[15]
        self.screen_scale_rate_value = ui_info[16]
        self.times_mode = ui_info[17]
        self.custom_mark_image_value = ui_info[18] if len(ui_info) > 18 else ""

        # 日志批处理：每 150ms 统一写入一次，避免每条 print 都触发富文本布局
        self._log_buffer = []
        self._log_pending_chars = 0
        self._log_timer = PyQt5.QtCore.QTimer(self)
        self._log_timer.setInterval(150)
        self._log_timer.timeout.connect(self._flush_log_buffer)

        # 控制台消息捕获并输出到运行日志
        sys.stdout = EmitStr(text_writ=self.output_write)  # 输出结果重定向
        sys.stderr = EmitStr(text_writ=self.output_write)  # 错误输出重定向

        # 继承重新设置GUI初始状态
        self.btn_pause.setEnabled(False)
        self.btn_pause.hide()
        self.btn_resume.setEnabled(False)
        self.btn_resume.hide()
        self.btn_stop.setEnabled(False)
        self.btn_stop.hide()
        self.btn_exit.show()
        self.loop_progress.setValue(0)
        self.select_targetpic_path_btn.hide()
        self.setWindowIcon(QIcon(os.path.join(abspath(dirname(__file__)), 'img', 'logo.ico')))
        manual_url = pathlib.PureWindowsPath(abspath(dirname(__file__)) + r'\modules\tools\manual.html')
        self.log_analysis_url = pathlib.PureWindowsPath(abspath(dirname(__file__)) + r'\modules\tools\log_analysis.html')
        self._clear_run_log("<br>"
                             "<p>本软件完全开源免费，不盈利不接受捐赠，作者不对使用该软件产生的一切后果负责！</p>"
                             "<p>本软件仅作学习用途，请勿用于其他非法途径！</p>"
                             "<p>本软件未对任何游戏或程序进行任何程度的修改，仅做辅助手段，帮助处理大量重复且乏味的操作！</p>"
                             "<br>"
                             "<p>你可以在以下地址下载：</p>"
                             "<p>脚本源码(git)："
                             "<a href='https://github.com/aicezam/SmartOnmyoji'>"
                             "https://github.com/aicezam/SmartOnmyoji</a></p>"
                             "<p>蓝奏云(密码yys)："
                             "<a href='https://isu.ink/yys'>"
                             "https://wwu.lanzouq.com/b03d5mdli</a></p>"
                             "<p>使用方法说明：<a href=" + manual_url.as_posix() + ">->点击查看</a></p> "
                             "<p>日志分析工具：<a href=" + self.log_analysis_url.as_posix() + ">->点击使用</a></p> "
                             "<br>"
                             "<p>🌟🌟🌟感谢你的使用，支持请 <a href='https://github.com/aicezam/SmartOnmyoji'>点star</a> 🌟🌟🌟</p>"
                             )

        # 加载config.ini文件中的默认参数
        self.click_deviation.setValue(self.click_deviation_value)  # 设置默认偏移量
        self.image_compression.setSliderPosition(int(self.img_compress_val_value * 100))  # 压缩截图默认值
        self.set_priority.setChecked(self.set_priority_status_value)
        self.debug.setChecked(self.debug_status_value)
        self.show_handle_title.setText(str(self.handle_title_value))
        self.show_handle_num.setText(str(self.handle_num_value))
        self.select_target_path_mode_combobox.setCurrentText(self.target_path_mode_value)
        if self.target_path_mode_value == '自定义':
            self.select_targetpic_path_btn.show()
        else:
            self.select_targetpic_path_btn.hide()
        self.interval_seconds.setValue(float(self.interval_seconds_value))
        self.interval_seconds_max.setValue(float(self.interval_seconds_value_max))
        self.loop_min.setValue(float(self.loop_min_value))
        self.show_target_path.setText(self.custom_target_path_value)
        self.screen_rate.setValue(float(self.screen_scale_rate_value))
        if self.run_mode_value == '正常-可后台':
            self.runmod_nomal.setChecked(True)
        else:
            self.runmod_compatibility.setChecked(True)
        if self.match_method_value == '模板匹配':
            self.template_matching.setChecked(True)
        else:
            self.sift_matching.setChecked(True)
        if self.process_num_value == '单开':
            self.process_num_one.setChecked(True)
            self.show_handle_title.show()
            self.show_handle_num.hide()
        else:
            self.process_num_more.setChecked(True)
            self.show_handle_num.show()
            self.show_handle_title.hide()
        if self.connect_mod_value == 'Windows程序':
            self.rd_btn_windows_mod.setChecked(True)
        else:
            self.rd_btn_android_adb.setChecked(True)
            self.btn_select_handle.setEnabled(False)
            self.show_handle_title.setEnabled(False)
            self.show_handle_num.setEnabled(False)
            self.process_num_one.setEnabled(False)
            self.process_num_more.setEnabled(False)

        if self.times_mode == "按分钟计算":
            self.run_by_min.setChecked(True)
        else:
            self.run_by_rounds.setChecked(True)

        # 程序多开（启动外部程序）参数
        (
            multi_open_path,
            multi_open_count,
            multi_open_interval,
            multi_open_use_v5,
            multi_open_v5_path,
        ) = ReadConfigFile().read_multi_open_info()
        self.multi_open_path.setText(str(multi_open_path or ""))
        self.multi_open_count.setValue(int(multi_open_count))
        self.multi_open_interval.setValue(float(multi_open_interval))
        self.multi_open_use_v5.setChecked(bool(multi_open_use_v5))
        self._v5_path = self._resolve_v5_path(multi_open_v5_path)
        self._update_v5_tooltip()

        self._theme_settings = ReadConfigFile().read_theme_settings()
        try:
            self.apply_theme(**self._theme_settings)
        except ValueError as error:
            print("<br>主题背景加载失败：%s" % error)
            self._theme_settings["background_image"] = ""
            self.apply_theme(**self._theme_settings)
        settings = self._theme_settings
        theme_index = self.theme_preset_combo.findData(settings["theme_name"])
        self.theme_preset_combo.setCurrentIndex(max(0, theme_index))
        self.theme_background_path.setText(settings["background_image"])
        self.theme_background_path.setToolTip(settings["background_image"])
        self.theme_opacity_slider.setValue(settings["background_opacity"])
        self.theme_opacity_label.setText(
            "%d%%" % settings["background_opacity"]
        )
        self.theme_bg_mode_combo.setCurrentIndex(
            max(0, self.theme_bg_mode_combo.findData(settings["background_mode"]))
        )
        self.theme_blur_slider.setValue(settings["background_blur"])
        self.theme_blur_label.setText(str(settings["background_blur"]))
        self.theme_darken_slider.setValue(settings["background_darken"])
        self.theme_darken_label.setText(str(settings["background_darken"]))
        self.theme_font_family_combo.setCurrentIndex(
            max(
                0,
                self.theme_font_family_combo.findData(settings["font_family"]),
            )
        )
        self.theme_font_size_slider.setValue(settings["font_size"])
        self.theme_font_size_label.setText("%dpt" % settings["font_size"])
        self.theme_radius_slider.setValue(settings["radius"])
        self.theme_radius_label.setText("%dpx" % settings["radius"])
        if settings["accent_override"]:
            self.theme_accent_label.setText(settings["accent_override"])
        self.theme_auto_enable.setChecked(settings["auto_enable"])
        self.theme_day_combo.setCurrentIndex(
            max(
                0,
                self.theme_day_combo.findData(settings["auto_day_theme"]),
            )
        )
        self.theme_night_combo.setCurrentIndex(
            max(
                0,
                self.theme_night_combo.findData(settings["auto_night_theme"]),
            )
        )
        self._set_time_edit(self.theme_day_time_edit, settings["auto_day_time"])
        self._set_time_edit(
            self.theme_night_time_edit, settings["auto_night_time"]
        )
        self._update_accent_preview()
        self.theme_hint_label.setText("背景已应用到设置页和日志区。")
        # 恢复上次保存的自动切换状态（未保存则按配置读取结果）
        self._apply_auto_theme_for_current_time(startup=True)
        if settings["auto_enable"]:
            self._ensure_theme_auto_timer()
        # Ctrl+T 一键深浅切换
        self._theme_shortcut = QShortcut(QKeySequence("Ctrl+T"), self)
        self._theme_shortcut.activated.connect(self._toggle_theme_light_dark)

        # 设置界面上显示的匹配目标文件夹的选项名称
        for i in range(len(target_file_name_list)):
            self.select_target_path_mode_combobox.setItemText(i, target_file_name_list[i][0])
        self._refresh_main_target_images(
            self.custom_mark_image_value,
        )

        # 绑定信号
        self.btn_start.clicked.connect(self.__on_clicked_btn_begin)
        self.btn_pause.clicked.connect(self.__on_clicked_btn_pause)
        self.btn_resume.clicked.connect(self.__on_clicked_btn_resume)
        self.btn_stop.clicked.connect(self.__on_clicked_btn_cancel)
        self.btn_exit.clicked.connect(self.__on_clicked_exit)
        self.log_clear_btn.clicked.connect(lambda: self._clear_run_log(""))
        self.log_copy_btn.clicked.connect(self._copy_run_log)
        self.select_target_path_mode_combobox.currentIndexChanged.connect(
            lambda: self.select_target_path_mode_btn_enable(self.select_target_path_mode_combobox.currentIndex()))
        self.btn_select_handle.clicked.connect(self.__on_click_btn_select_handle)
        self.select_targetpic_path_btn.clicked.connect(self.__on_click_btn_select_custom_path)
        self.config_set_btn.clicked.connect(self.__on_click_btn_config_set)
        self.theme_preset_combo.currentIndexChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_opacity_slider.valueChanged.connect(
            self._update_theme_opacity_label
        )
        self.theme_opacity_slider.valueChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_bg_mode_combo.currentIndexChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_blur_slider.valueChanged.connect(
            self._update_theme_blur_label
        )
        self.theme_blur_slider.valueChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_darken_slider.valueChanged.connect(
            self._update_theme_darken_label
        )
        self.theme_darken_slider.valueChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_accent_pick_btn.clicked.connect(self._pick_accent_color)
        self.theme_accent_reset_btn.clicked.connect(self._reset_accent_color)
        self.theme_font_family_combo.currentIndexChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_font_size_slider.valueChanged.connect(
            self._update_theme_font_size_label
        )
        self.theme_font_size_slider.valueChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_radius_slider.valueChanged.connect(
            self._update_theme_radius_label
        )
        self.theme_radius_slider.valueChanged.connect(
            self._preview_theme_from_controls
        )
        self.theme_gacha_btn.clicked.connect(self._roll_daily_theme)
        self.theme_export_btn.clicked.connect(self._export_theme_palette)
        self.theme_import_btn.clicked.connect(self._import_theme_palette)
        self.theme_auto_enable.toggled.connect(self._on_auto_theme_toggled)
        self.theme_choose_image_btn.clicked.connect(self._choose_theme_image)
        self.theme_clear_image_btn.clicked.connect(self._clear_theme_image)
        self.theme_reset_btn.clicked.connect(self._reset_theme_controls)
        self.theme_save_btn.clicked.connect(self._save_theme_settings)
        self.targetpic_path_btn.clicked.connect(self.__on_click_btn_target_pic_folder_open)
        self.image_order_btn.clicked.connect(self.__on_click_btn_image_order)
        self.btn_select_multi_open_path.clicked.connect(
            self.__on_click_btn_select_multi_open_path
        )
        self.btn_multi_open.clicked.connect(self.__on_clicked_btn_multi_open)
        self.multi_open_path.editingFinished.connect(self._save_multi_open_config)
        self.multi_open_count.valueChanged.connect(
            lambda _value: self._save_multi_open_config()
        )
        self.multi_open_interval.valueChanged.connect(
            lambda _value: self._save_multi_open_config()
        )
        self.multi_open_use_v5.stateChanged.connect(
            lambda _state: self._save_multi_open_config()
        )
        self.btn_select_v5_path.clicked.connect(self.__on_click_btn_select_v5_path)
        self.multi_open_finished_signal.connect(self._on_multi_open_finished)

        self.mouse_click_signal.connect(self._log_mouse_click)
        self.mouse_listener = Listener(on_click=self._on_global_mouse_click)
        self.mouse_listener.start()

        # 异步检查更新，避免联网超时阻塞窗口显示
        self.update_status_signal.connect(self._on_update_status)
        threading.Thread(target=self._check_update_async, daemon=True).start()
        if (
            self.rd_btn_windows_mod.isChecked()
            and self.show_handle_title.text().strip()
        ):
            self._start_handle_lookup(clear_run_log=False, preserve_on_failure=True)

    # 控制台消息重定向槽函数：先缓存，定时批量写入运行日志
    def output_write(self, text):
        if not text:
            return
        self._log_buffer.append(text)
        self._log_pending_chars += len(text)
        if self._log_pending_chars >= 16384:
            self._flush_log_buffer()
        elif not self._log_timer.isActive():
            self._log_timer.start()

    def _flush_log_buffer(self):
        if not self._log_buffer:
            self._log_timer.stop()
            return
        text = "".join(self._log_buffer)
        self._log_buffer = []
        self._log_pending_chars = 0
        auto_scroll = self.log_follow.isChecked()
        scrollbar = self.run_log.verticalScrollBar()
        old_scroll_value = scrollbar.value()
        cursor = self.run_log.textCursor()
        if auto_scroll:
            cursor.movePosition(QTextCursor.End)
        try:
            cursor.insertHtml(text)
        except Exception:
            cursor.insertText(text)
        self.run_log.setTextCursor(cursor)
        if auto_scroll:
            scrollbar.setValue(scrollbar.maximum())
        else:
            scrollbar.setValue(old_scroll_value)
        if not self._log_buffer:
            self._log_timer.stop()

    def _clear_run_log(self, text=""):
        self._log_buffer = []
        self._log_pending_chars = 0
        self._log_timer.stop()
        self.run_log.setText(text)
        if hasattr(self, "log_follow") and self.log_follow.isChecked():
            self.run_log.moveCursor(QTextCursor.End)

    def _copy_run_log(self):
        QApplication.clipboard().setText(self.run_log.toPlainText())

    def _check_update_async(self):
        try:
            status = self.get_update_status(now_tag)
            if status:
                self.update_status_signal.emit(status[1] + status[2])
        except Exception:
            pass

    def _on_update_status(self, text):
        if text:
            self.output_write(
                "<br><p style='font-weight:bold;color:rgb(255, 136, 17);'>"
                + text
                + "</p>"
            )

    def _on_global_mouse_click(self, x, y, _, pressed):
        if pressed:
            self.mouse_click_signal.emit(int(x), int(y))

    def _log_mouse_click(self, x, y):
        if not self.rd_btn_windows_mod.isChecked():
            return

        target_handles = self._get_target_window_handles()
        if not target_handles:
            return

        clicked_handle = WindowFromPoint((x, y))
        visited_handles = set()
        while clicked_handle and clicked_handle not in visited_handles:
            if clicked_handle in target_handles and IsWindow(clicked_handle):
                local_x, local_y = ScreenToClient(clicked_handle, (x, y))
                _, _, client_width, client_height = GetClientRect(clicked_handle)
                if 0 <= local_x < client_width and 0 <= local_y < client_height:
                    self.output_write(
                        f"<br>鼠标点击坐标: [ {local_x} , {local_y} ]"
                    )
                return
            visited_handles.add(clicked_handle)
            clicked_handle = GetParent(clicked_handle)

    def _get_target_window_handles(self):
        if self.process_num_one.isChecked():
            handle = HandleSet(self.show_handle_title.text(), 0).get_handle_num
            return [int(handle)] if handle else []

        handles = []
        for handle_text in self.show_handle_num.text().split(","):
            try:
                handle = int(handle_text.strip())
            except ValueError:
                continue
            if handle:
                resolved_handle = HandleSet("", handle).get_handle_num
                if resolved_handle and resolved_handle not in handles:
                    handles.append(resolved_handle)
        return handles

    def _stop_mouse_listener(self):
        if self.mouse_listener.is_alive():
            self.mouse_listener.stop()

    def closeEvent(self, event):
        # 先协作停止匹配线程，避免窗口销毁后线程继续访问 UI
        thread = getattr(self, "matching_thread", None)
        if thread is not None and thread.isRunning():
            thread.cancel()
            if not thread.wait(5000):
                print("<br>警告：匹配线程未能在 5 秒内退出，尝试强制终止。")
                thread.terminate()
                thread.wait(1000)
        self._flush_log_buffer()
        self._stop_mouse_listener()
        super().closeEvent(event)

    # 根据下拉框内容，设置自定义文件夹按钮是否可点击
    def select_target_path_mode_btn_enable(self, tag):
        if tag == 7:
            self.select_targetpic_path_btn.show()
        else:
            self.select_targetpic_path_btn.hide()
            self.show_target_path.setText('')
        self._refresh_main_target_images()

    # 开始按钮被点击的槽函数
    def __on_clicked_btn_begin(self):
        # self.run_log.setTextInteractionFlags(PyQt5.QtCore.Qt.NoTextInteraction)  # 禁止选中
        self.btn_start.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_start.hide()
        self.btn_pause.show()
        self.btn_resume.hide()
        self.btn_stop.show()
        self.set_edit_enabled(False)
        self._clear_run_log('')
        self.matching_thread = MatchingThread(self)  # 创建线程
        self.matching_thread.quit_signal.connect(self._quit_application)  # “关闭脚本”结束时由主线程关窗
        self.matching_thread.finished_signal.connect(self.thread_finished)  # 线程信号和槽连接，任务正常结束重置按钮状态
        self.matching_thread.progress_val_signal.connect(self.loop_progress.setValue)  # 线程信号和槽连接，设置进度条
        self.matching_thread.clean_run_log_signal.connect(self._clear_run_log)  # 线程信号和槽连接，清空日志
        sleep(0.1)
        self.matching_thread.start()

    # 暂停按钮被点击的槽函数
    def __on_clicked_btn_pause(self):
        print("<br>---已暂停!---")
        print("<br>日志分析工具：<a href=" + self.log_analysis_url.as_posix() + ">->点击使用</a><br>")
        self.btn_start.setEnabled(False)
        self.btn_pause.setEnabled(False)
        self.btn_resume.setEnabled(True)
        self.btn_stop.setEnabled(True)
        self.btn_resume.show()
        self.btn_pause.hide()
        sleep(0.1)
        self.matching_thread.pause()

    # 恢复按钮被点击的槽函数
    def __on_clicked_btn_resume(self):
        self.btn_start.setEnabled(False)
        self.btn_pause.setEnabled(True)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(True)
        self.btn_resume.hide()
        self.btn_pause.show()
        sleep(0.1)
        self.matching_thread.resume()

    # 停止按钮被点击的槽函数
    def __on_clicked_btn_cancel(self):
        print("<br>---已终止!---")
        print("<br>日志分析工具：<a href=" + self.log_analysis_url.as_posix() + ">->点击使用</a><br>")
        # 不立即恢复“开始”按钮：等线程真正退出后由 thread_finished 统一恢复，
        # 避免旧线程还在跑就启动新线程。
        self.btn_pause.setEnabled(False)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(False)
        self.btn_pause.hide()
        self.btn_resume.hide()
        self.btn_stop.hide()
        self.matching_thread.cancel()

    # 正常完成后的槽函数
    def thread_finished(self):
        self.btn_start.setEnabled(True)
        self.btn_pause.setEnabled(False)
        self.btn_resume.setEnabled(False)
        self.btn_stop.setEnabled(False)
        self.set_edit_enabled(True)
        self.btn_start.show()
        self.btn_pause.hide()
        self.btn_resume.hide()
        self.btn_stop.hide()

    def _quit_application(self):
        """“关闭脚本”结束动作：在工作线程发信号，由主线程关闭窗口"""
        self._flush_log_buffer()
        self.close()

    # 获取目标窗体的槽函数
    def __on_click_btn_select_handle(self):
        self._start_handle_lookup(clear_run_log=True)

    def _start_handle_lookup(self, clear_run_log=True, preserve_on_failure=False):
        if self.thread_1 is not None and self.thread_1.isRunning():
            return
        if clear_run_log:
            self._clear_run_log('')
        self.btn_select_handle.setEnabled(False)
        self.thread_1 = GetActiveWindowThread(
            self, preserve_on_failure=preserve_on_failure
        )
        if self.process_num_one.isChecked():  # 如果单开
            self.thread_1.active_window_signal.connect(self.show_handle_title.setText)
        else:  # 如果多开
            self.thread_1.active_window_signal.connect(self.show_handle_num.setText)
        self.thread_1.finished.connect(self._on_handle_lookup_finished)
        self.thread_1.start()

    def _on_handle_lookup_finished(self):
        self.btn_select_handle.setEnabled(self.rd_btn_windows_mod.isChecked())

    # 点击选择自定义文件夹
    def __on_click_btn_select_custom_path(self):
        current_path = abspath(dirname(__file__))  # 当前路径
        custom_path = QFileDialog.getExistingDirectory(None, "选择文件夹", current_path + r'\img')  # 起始路径
        if custom_path:
            self.show_target_path.setText(custom_path)  # 显示路径
            self._refresh_main_target_images()

    # 模板管理按钮：识别顺序、采集、删除、自定义mark 一站式管理
    def __on_click_btn_image_order(self):
        target_mode = self.select_target_path_mode_combobox.currentText()
        custom_path = self.show_target_path.text() if target_mode == "自定义" else ""
        folder_path = GetTargetPicInfo(
            target_mode, custom_path
        ).get_target_folder_path()
        if not folder_path or not os.path.isdir(folder_path):
            print("<br>模板图片管理：请先选择有效的目标模板文件夹！")
            return
        dialog = TemplateManagerDialog(
            folder_path,
            current_mark_name=self.custom_mark_image.currentData() or "",
            on_mark_set=self._set_custom_mark_image,
            capture_source=self._get_capture_source,
            on_capture_saved=self._refresh_main_target_images,
            on_image_renamed=self._refresh_main_target_images,
            parent=self,
        )
        if dialog.exec_():
            print(
                f"<br>模板图片管理：识别顺序已保存 [ {folder_path} ]，"
                "下次开始匹配时生效。"
            )

    def _set_custom_mark_image(self, mark_name):
        """管理对话框的 mark 回调：写入隐藏的 custom_mark_image 下拉框"""
        index = self.custom_mark_image.findData(mark_name or "")
        if index >= 0:
            self.custom_mark_image.setCurrentIndex(index)

    # 供模板管理对话框读取截图模式和目标窗口句柄；实际截图在工作线程中完成
    def _get_capture_source(self):
        connect_mod = (
            "Windows程序" if self.rd_btn_windows_mod.isChecked() else "Android-手机"
        )
        hwnd = 0
        if connect_mod == "Windows程序":
            if self.process_num_one.isChecked():
                hwnd = HandleSet(self.show_handle_title.text(), 0).get_handle_num
            else:
                for handle_text in str(self.show_handle_num.text()).split(","):
                    try:
                        hwnd = int(handle_text.strip())
                    except ValueError:
                        continue
                    if hwnd:
                        break
        return connect_mod, hwnd

    # ---- 程序多开（启动外部程序） ---------------------------------- #
    def _save_multi_open_config(self):
        try:
            ReadConfigFile().writ_config_multi_open(
                self.multi_open_path.text().strip(),
                int(self.multi_open_count.value()),
                float(self.multi_open_interval.value()),
                bool(self.multi_open_use_v5.isChecked()),
                self._v5_path or "",
            )
        except Exception as error:
            print(f"<br>保存程序多开配置失败：{error}")

    # ------------------------------------------------------------------ #
    #  主题设置
    # ------------------------------------------------------------------ #
    @staticmethod
    def _set_time_edit(time_edit, text):
        try:
            hour, minute = str(text or "").split(":")[:2]
            time_edit.setTime(
                QtCore.QTime(
                    max(0, min(23, int(hour))),
                    max(0, min(59, int(minute))),
                )
            )
        except (ValueError, TypeError):
            pass

    def _theme_control_values(self):
        """收集全部主题设置，键与 ReadConfigFile.write_theme_settings 对齐。"""
        return dict(
            theme_name=self.theme_preset_combo.currentData(),
            background_image=self.theme_background_path.text(),
            background_opacity=self.theme_opacity_slider.value(),
            background_mode=self.theme_bg_mode_combo.currentData(),
            background_blur=self.theme_blur_slider.value(),
            background_darken=self.theme_darken_slider.value(),
            accent_override=self._accent_override,
            font_family=self.theme_font_family_combo.currentData(),
            font_size=self.theme_font_size_slider.value(),
            radius=self.theme_radius_slider.value(),
            auto_enable=self.theme_auto_enable.isChecked(),
            auto_day_theme=self.theme_day_combo.currentData(),
            auto_night_theme=self.theme_night_combo.currentData(),
            auto_day_time=self.theme_day_time_edit.time().toString("HH:mm"),
            auto_night_time=self.theme_night_time_edit.time().toString("HH:mm"),
        )

    def _preview_theme_from_controls(self, _value=None):
        try:
            self.apply_theme(**self._theme_control_values())
            self.theme_hint_label.setText("预览已更新，点击“保存主题”以保留设置。")
        except ValueError as error:
            QMessageBox.warning(self, "主题预览失败", str(error))

    def _update_theme_opacity_label(self, value):
        self.theme_opacity_label.setText("%d%%" % value)

    def _update_theme_blur_label(self, value):
        self.theme_blur_label.setText(str(value))

    def _update_theme_darken_label(self, value):
        self.theme_darken_label.setText(str(value))

    def _update_theme_font_size_label(self, value):
        self.theme_font_size_label.setText("%dpt" % value)

    def _update_theme_radius_label(self, value):
        self.theme_radius_label.setText("%dpx" % value)

    def _update_accent_preview(self):
        palette = self._resolve_current_palette()
        self.theme_accent_preview.setStyleSheet(
            "background-color: %s; border: 1px solid #888;"
            % palette["ACCENT"]
        )

    def _resolve_current_palette(self):
        from modules.ui import _resolve_theme_key

        palette = dict(_resolve_theme_key(self.theme_preset_combo.currentData()))
        if self._accent_override:
            palette["ACCENT"] = self._accent_override
        return palette

    def _pick_accent_color(self):
        initial = self._accent_override or self._resolve_current_palette()["ACCENT"]
        color = QColorDialog.getColor(
            QColor(initial), self, "选择强调色"
        )
        if not color.isValid():
            return
        self._accent_override = color.name()
        self.theme_accent_label.setText(color.name())
        self._update_accent_preview()
        self._preview_theme_from_controls()

    def _reset_accent_color(self):
        self._accent_override = ""
        self.theme_accent_label.setText("跟随配色")
        self._update_accent_preview()
        self._preview_theme_from_controls()

    def _toggle_theme_light_dark(self):
        current = self.theme_preset_combo.currentData()
        from modules.ui import _LIGHT_THEME_KEYS, _DARK_THEME_KEYS

        target_list = (
            _DARK_THEME_KEYS if current in _LIGHT_THEME_KEYS else _LIGHT_THEME_KEYS
        )
        target = target_list[0] if current in _LIGHT_THEME_KEYS else target_list[-1]
        index = self.theme_preset_combo.findData(target)
        if index < 0:
            return
        self.theme_preset_combo.setCurrentIndex(index)
        self.theme_hint_label.setText("已切换到「%s」（Ctrl+T 可随时切换）。"
                                       % self.theme_preset_combo.currentText())

    def _on_auto_theme_toggled(self, checked):
        if checked:
            self._ensure_theme_auto_timer()
            self._apply_auto_theme_for_current_time()
        else:
            timer = getattr(self, "_theme_auto_timer", None)
            if timer is not None:
                timer.stop()

    def _ensure_theme_auto_timer(self):
        timer = getattr(self, "_theme_auto_timer", None)
        if timer is None:
            timer = QtCore.QTimer(self)
            timer.setInterval(5 * 60 * 1000)
            timer.timeout.connect(self._apply_auto_theme_for_current_time)
            self._theme_auto_timer = timer
        timer.start()

    def _apply_auto_theme_for_current_time(self, startup=False):
        if not self.theme_auto_enable.isChecked():
            return
        now = QtCore.QTime.currentTime()
        day_start = self.theme_day_time_edit.time()
        night_start = self.theme_night_time_edit.time()
        is_daytime = (
            day_start <= now < night_start
            if day_start <= night_start
            else not (night_start <= now < day_start)
        )
        target_key = (
            self.theme_day_combo.currentData()
            if is_daytime
            else self.theme_night_combo.currentData()
        )
        if target_key == self.theme_preset_combo.currentData():
            return
        index = self.theme_preset_combo.findData(target_key)
        if index >= 0:
            self.theme_preset_combo.setCurrentIndex(index)
            if startup:
                self._preview_theme_from_controls()
            else:
                self.theme_hint_label.setText(
                    "已按时间段自动切换到「%s」。"
                    % self.theme_preset_combo.currentText()
                )

    def _roll_daily_theme(self):
        from modules.ui import _THEME_LABELS

        current = self.theme_preset_combo.currentData()
        candidates = [
            key
            for key in _THEME_LABELS
            if key != current
        ]
        picked = random.choice(candidates)
        index = self.theme_preset_combo.findData(picked)
        if index < 0:
            return
        self.theme_preset_combo.setCurrentIndex(index)
        if picked == "gold":
            QMessageBox.information(
                self, "SSR！", "恭喜抽中 SSR 主题「鎏金夜（阴阳师）」！"
            )
        else:
            self.theme_hint_label.setText(
                "今日随缘抽中「%s」，点击保存后生效。"
                % self.theme_preset_combo.currentText()
            )

    def _export_theme_palette(self):
        from modules.ui import _resolve_theme_key, _PALETTE_KEYS

        palette = _resolve_theme_key(self.theme_preset_combo.currentData())
        name = self.theme_preset_combo.currentText()
        payload = {
            "__smartonmyoji_theme_export__": True,
            "name": name,
            "palette": {key: palette[key] for key in _PALETTE_KEYS},
        }
        default_name = re.sub(r'[\\/:*?"<>|]', "_", name) + ".json"
        file_path, _filter = QFileDialog.getSaveFileName(
            self, "导出配色", default_name, "主题配色 (*.json)"
        )
        if not file_path:
            return
        try:
            with open(file_path, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2)
        except OSError as error:
            QMessageBox.warning(self, "导出失败", "无法写入文件：\n%s" % error)
            return
        self.theme_hint_label.setText("配色已导出到 %s" % file_path)

    def _import_theme_palette(self):
        from modules.ui import _load_custom_themes, _save_custom_themes

        file_path, _filter = QFileDialog.getOpenFileName(
            self, "导入配色", "", "主题配色 (*.json)"
        )
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError) as error:
            QMessageBox.warning(self, "导入失败", "无法读取文件：\n%s" % error)
            return
        if not isinstance(data, dict) or not data.get(
            "__smartonmyoji_theme_export__"
        ):
            QMessageBox.warning(
                self, "导入失败", "文件格式不正确，不是有效的主题配色文件。"
            )
            return
        palette = data.get("palette")
        if not isinstance(palette, dict):
            QMessageBox.warning(self, "导入失败", "配色数据缺失。")
            return
        from modules.ui import _validate_palette

        if not _validate_palette(palette):
            QMessageBox.warning(
                self, "导入失败", "配色数据不完整或颜色值无效。"
            )
            return
        base_name = str(data.get("name") or "自定义主题").strip() or "自定义主题"
        palettes = _load_custom_themes()
        name = base_name
        serial = 2
        while ("custom:" + name) in palettes:
            name = "%s (%d)" % (base_name, serial)
            serial += 1
        key = "custom:" + name
        palettes[key] = {k: str(v) for k, v in palette.items()}
        if not _save_custom_themes(palettes):
            QMessageBox.warning(
                self, "导入失败", "无法写入自定义主题文件，请检查权限。"
            )
            return
        self._refresh_theme_preset_combo()
        index = self.theme_preset_combo.findData(key)
        if index >= 0:
            self.theme_preset_combo.setCurrentIndex(index)
        self._preview_theme_from_controls()
        self.theme_hint_label.setText("已导入自定义主题「%s」。" % name)

    def _choose_theme_image(self):
        image_path, _filter = QFileDialog.getOpenFileName(
            self,
            "选择背景图片",
            self.theme_background_path.text(),
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if not image_path:
            return
        if QPixmap(image_path).isNull():
            QMessageBox.warning(self, "图片无效", "无法读取所选背景图片。")
            return
        self.theme_background_path.setText(image_path)
        self.theme_background_path.setToolTip(image_path)
        self._preview_theme_from_controls()

    def _clear_theme_image(self):
        self.theme_background_path.clear()
        self.theme_background_path.setToolTip("")
        self._preview_theme_from_controls()

    def _reset_theme_controls(self):
        self.theme_preset_combo.setCurrentIndex(
            self.theme_preset_combo.findData("light")
        )
        self.theme_background_path.clear()
        self.theme_background_path.setToolTip("")
        self.theme_opacity_slider.setValue(35)
        self.theme_bg_mode_combo.setCurrentIndex(0)
        self.theme_blur_slider.setValue(0)
        self.theme_darken_slider.setValue(0)
        self.theme_font_family_combo.setCurrentIndex(0)
        self.theme_font_size_slider.setValue(10)
        self.theme_radius_slider.setValue(6)
        self._reset_accent_color()
        self._preview_theme_from_controls()

    def _save_theme_settings(self):
        settings = self._theme_control_values()
        try:
            self.apply_theme(**settings)
            ReadConfigFile().write_theme_settings(**settings)
        except (OSError, ValueError) as error:
            self.theme_hint_label.setText("保存失败，请检查设置或文件权限。")
            QMessageBox.warning(
                self, "主题保存失败", "无法保存主题设置：\n%s" % error
            )
            return
        self._theme_settings = settings
        self.theme_hint_label.setText("主题设置已保存。")

    @staticmethod
    def _resolve_v5_path(configured=""):
        configured = str(configured or "").strip()
        project_parent = dirname(dirname(__file__))
        candidates = []
        if configured:
            candidates.append(configured)
        candidates.extend(
            [
                os.path.join(project_parent, "v5多开器", "V5.exe"),
                os.path.join(dirname(__file__), "v5多开器", "V5.exe"),
                os.path.join(os.getcwd(), "v5多开器", "V5.exe"),
            ]
        )
        for candidate in candidates:
            if candidate and os.path.isfile(candidate):
                return abspath(candidate)
        if configured:
            return abspath(configured)
        return abspath(candidates[1])

    def _update_v5_tooltip(self):
        path = self._v5_path or ""
        self.multi_open_use_v5.setToolTip(
            "调用 V5 程序多开器实现 Hook 级隔离；仅支持 32 位目标程序。\nV5: %s" % path
        )
        self.btn_select_v5_path.setToolTip("选择 V5.exe（当前：%s）" % path)

    def __on_click_btn_select_v5_path(self):
        start_dir = dirname(dirname(__file__))
        if self._v5_path:
            current_dir = dirname(self._v5_path)
            if current_dir and os.path.isdir(current_dir):
                start_dir = current_dir
        v5_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择 V5.exe",
            start_dir,
            "V5.exe (V5.exe);;程序 (*.exe)",
        )
        if v5_path:
            self._v5_path = abspath(v5_path)
            self.multi_open_use_v5.setChecked(True)
            self._update_v5_tooltip()
            self._save_multi_open_config()

    def __on_click_btn_select_multi_open_path(self):
        current_path = self.multi_open_path.text().strip()
        start_dir = abspath(dirname(__file__))
        if current_path:
            current_dir = dirname(current_path)
            if current_dir and os.path.isdir(current_dir):
                start_dir = current_dir
        program_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择要运行的 .exe 程序",
            start_dir,
            "程序 (*.exe)",
        )
        if program_path:
            self.multi_open_path.setText(program_path)
            self._save_multi_open_config()

    def __on_clicked_btn_multi_open(self):
        program_path = self.multi_open_path.text().strip()
        if not program_path or not os.path.isfile(program_path):
            print("<br>程序多开：请选择有效的程序文件路径！")
            return
        if os.path.splitext(program_path)[1].lower() != ".exe":
            print("<br>程序多开：目前只支持 .exe 程序！")
            return

        instance_count = int(self.multi_open_count.value())
        interval_seconds = float(self.multi_open_interval.value())
        use_v5 = bool(self.multi_open_use_v5.isChecked())

        if use_v5:
            v5_path = self._resolve_v5_path(self._v5_path)
            self._v5_path = v5_path
            if not os.path.isfile(v5_path):
                print("<br>程序多开：未找到 V5.exe，请点“选择 V5”指定 V5 多开器。")
                return
            if not is_32bit_exe(program_path):
                print(
                    "<br>程序多开：V5 仅支持 32 位程序。"
                    "请选择 32 位的 Launch.exe，不要选择 64 位的 onmyoji.exe。"
                )
                return
            self._save_multi_open_config()
            self.btn_multi_open.setEnabled(False)
            self.btn_select_multi_open_path.setEnabled(False)
            self.multi_open_path.setEnabled(False)
            self.multi_open_count.setEnabled(False)
            self.multi_open_interval.setEnabled(False)
            self.multi_open_use_v5.setEnabled(False)
            self.btn_select_v5_path.setEnabled(False)
            print(
                f"<br>程序多开：使用 V5 隔离多开 [ {os.path.basename(program_path)} ]，"
                f"数量 [ {instance_count} ]，间隔 [ {interval_seconds:g} ] 秒"
            )
            threading.Thread(
                target=self._launch_v5_programs,
                args=(program_path, instance_count, interval_seconds, v5_path),
                daemon=True,
            ).start()
            return

        self._save_multi_open_config()
        self.btn_multi_open.setEnabled(False)
        self.btn_select_multi_open_path.setEnabled(False)
        self.multi_open_path.setEnabled(False)
        self.multi_open_count.setEnabled(False)
        self.multi_open_interval.setEnabled(False)
        self.multi_open_use_v5.setEnabled(False)
        self.btn_select_v5_path.setEnabled(False)
        print(
            f"<br>程序多开：开始运行 [ {os.path.basename(program_path)} ]，"
            f"数量 [ {instance_count} ]，间隔 [ {interval_seconds:g} ] 秒"
        )
        threading.Thread(
            target=self._launch_programs,
            args=(program_path, instance_count, interval_seconds),
            daemon=True,
        ).start()

    def _launch_v5_programs(self, program_path, instance_count, interval_seconds, v5_path):
        try:
            V5MultiOpen(
                v5_path,
                program_path,
                instance_count,
                interval_seconds,
                logger=lambda message: print(f"<br>程序多开：{message}"),
            ).run()
        except Exception as error:
            print(f"<br>程序多开：V5 多开失败：{error}")
        finally:
            try:
                self.multi_open_finished_signal.emit()
            except RuntimeError:
                pass

    def _launch_programs(self, program_path, instance_count, interval_seconds):
        launched = []  # (index, process)
        reported_exits = set()
        try:
            for index in range(1, instance_count + 1):
                try:
                    process = self._launch_program(program_path)
                    launched.append((index, process))
                    print(
                        f"<br>程序多开：已运行第 [ {index} / {instance_count} ] 个："
                        f"{os.path.basename(program_path)}，PID [ {process.pid} ]"
                    )
                except Exception as error:
                    print(
                        f"<br>程序多开：第 [ {index} / {instance_count} ] 个运行失败：{error}"
                    )
                if index < instance_count:
                    sleep(interval_seconds)
                    # 检查前面已启动的进程是否还活着，便于确认目标程序是否只允许单实例
                    for launched_index, launched_process in launched:
                        if (
                            launched_index not in reported_exits
                            and launched_process.poll() is not None
                        ):
                            reported_exits.add(launched_index)
                            print(
                                f"<br>程序多开：第 [ {launched_index} ] 个进程"
                                f"（PID {launched_process.pid}）已退出"
                            )
        finally:
            alive = [
                index
                for index, process in launched
                if process.poll() is None
            ]
            print(
                f"<br>程序多开：完成，启动 [ {len(launched)} / {instance_count} ] 个，"
                f"仍在运行 [ {len(alive)} ] 个"
            )
            if len(alive) < len(launched):
                print(
                    "<br>程序多开：提示：有进程已退出。若目标程序是单实例启动器，"
                    "重复运行可能会关闭前一个实例，或启动后自动退出；"
                    "这类程序需要其自带的多开入口，或 V5 那种 Hook 级隔离。"
                )
            try:
                self.multi_open_finished_signal.emit()
            except RuntimeError:
                pass

    @staticmethod
    def _launch_program(program_path):
        if os.path.splitext(program_path)[1].lower() != ".exe":
            raise ValueError("只支持 .exe 程序")
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        return subprocess.Popen(
            [program_path],
            cwd=dirname(program_path) or None,
            creationflags=creationflags,
        )

    def _on_multi_open_finished(self):
        self.btn_multi_open.setEnabled(True)
        self.btn_select_multi_open_path.setEnabled(True)
        self.multi_open_path.setEnabled(True)
        self.multi_open_count.setEnabled(True)
        self.multi_open_interval.setEnabled(True)
        self.multi_open_use_v5.setEnabled(True)
        self.btn_select_v5_path.setEnabled(True)

    def _refresh_main_target_images(self, preferred_mark_name=None):
        if preferred_mark_name is None:
            preferred_mark_name = self.custom_mark_image.currentData()

        target_mode = self.select_target_path_mode_combobox.currentText()
        custom_path = (
            self.show_target_path.text() if target_mode == "自定义" else ""
        )
        target_folder = GetTargetPicInfo(
            target_mode, custom_path
        ).get_target_folder_path()

        image_paths_by_name = {}
        if target_folder and os.path.isdir(target_folder):
            def report_walk_error(error):
                print(f"<br>读取主任务模板目录失败：{error}")

            for current_dir, _, filenames in os.walk(
                target_folder, onerror=report_walk_error
            ):
                for filename in sorted(filenames, key=str.lower):
                    extension = os.path.splitext(filename)[1].lower()
                    if extension in (".jpg", ".jpeg", ".png"):
                        image_name = os.path.splitext(filename)[0]
                        image_path = os.path.join(current_dir, filename)
                        image_paths_by_name.setdefault(image_name, image_path)

        combo = self.custom_mark_image
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("不自定义", "")
        for image_name in sorted(image_paths_by_name):
            combo.addItem(image_name, image_name)
            combo.setItemData(
                combo.count() - 1,
                image_paths_by_name[image_name],
                PyQt5.QtCore.Qt.UserRole + 1,
            )

        selected_index = combo.findData(preferred_mark_name or "")
        combo.setCurrentIndex(selected_index if selected_index >= 0 else 0)
        combo.blockSignals(False)

        self.flow_body_editor.set_target_folder(target_folder)

    # 配置文件修改按钮
    @staticmethod
    def __on_click_btn_config_set():
        current_path = abspath(dirname(__file__))  # 当前路径
        cmd = 'notepad ' + current_path + r'\modules\config.ini'
        # os.system(cmd)  # 使用cmd命令打开配置文件,使用subprocess替换system后，打包成exe不会弹出cmd窗口
        subprocess.call(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # 打开模板文件夹按钮
    @staticmethod
    def __on_click_btn_target_pic_folder_open():
        folder_path = abspath(dirname(__file__)) + r'\img'  # 当前路径
        os.startfile(folder_path)

    @staticmethod
    def get_update_status(now_tag1):
        """从 GitHub 获取更新状态（在后台线程调用）"""
        url = r"https://api.github.com/repos/aicezam/SmartOnmyoji/releases/latest"
        try:
            header = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/107.0.0.0 Safari/537.36 Edg/107.0.1418.42"}
            request = urllib.request.Request(url, headers=header)
            response = urllib.request.urlopen(request, timeout=2).read().decode('utf8')
            tag_name = json.loads(response)["tag_name"]
            latest_version = tuple(int(x) for x in re.findall(r"\d+", tag_name))
            current_version = tuple(int(x) for x in re.findall(r"\d+", now_tag1))
            if latest_version and current_version and latest_version > current_version:
                return True, "检测到更新，当前最新版：", tag_name
            return False
        except Exception:
            return False

    # 退出程序的槽函数
    def __on_clicked_exit(self):
        thread = getattr(self, "matching_thread", None)
        if thread is not None and thread.isRunning():
            thread.cancel()
            if not thread.wait(5000):
                thread.terminate()
                thread.wait(1000)
        self._flush_log_buffer()
        self._stop_mouse_listener()
        sys.exit(0)

    # 开始运行后，禁用编辑
    def set_edit_enabled(self, bool_val=False):
        self.if_end_do.setEnabled(bool_val)
        self.template_matching.setEnabled(bool_val)
        self.sift_matching.setEnabled(bool_val)
        self.runmod_nomal.setEnabled(bool_val)
        self.runmod_compatibility.setEnabled(bool_val)
        self.debug.setEnabled(bool_val)
        self.flow_body_enabled.setEnabled(bool_val)
        self.select_target_path_mode_combobox.setEnabled(bool_val)
        if self.rd_btn_windows_mod.isChecked():
            self.show_handle_title.setEnabled(bool_val)
            self.show_handle_num.setEnabled(bool_val)
            self.btn_select_handle.setEnabled(bool_val)
            self.process_num_one.setEnabled(bool_val)
            self.process_num_more.setEnabled(bool_val)
        self.rd_btn_windows_mod.setEnabled(bool_val)
        self.rd_btn_android_adb.setEnabled(bool_val)
        self.show_target_path.setEnabled(bool_val)
        self.select_targetpic_path_btn.setEnabled(bool_val)
        self.interval_seconds.setEnabled(bool_val)
        self.interval_seconds_max.setEnabled(bool_val)
        self.loop_min.setEnabled(bool_val)
        self.click_deviation.setEnabled(bool_val)
        self.image_compression.setEnabled(bool_val)
        self.set_priority.setEnabled(bool_val)
        self.config_set_btn.setEnabled(bool_val)
        self.targetpic_path_btn.setEnabled(bool_val)
        self.image_order_btn.setEnabled(bool_val)
        self.flow_body_editor.setEnabled(bool_val)
        self.screen_rate.setEnabled(bool_val)
        self.run_by_min.setEnabled(bool_val)
        self.run_by_rounds.setEnabled(bool_val)


class EmitStr(PyQt5.QtCore.QObject):
    """
    定义一个信号类，sys.stdout有个write方法，通过重定向，
    每当有新字符串输出时就会触发下面定义的write函数，进而发出信号
    """
    text_writ = PyQt5.QtCore.pyqtSignal(str)

    def write(self, text):
        self.text_writ.emit(str(text))

    def flush(self):
        # print(..., flush=True) 或第三方库调用 flush 时不应报错
        pass


def except_out_config(exc_type, value, tb):
    print('<br>Error Information:')
    print('<br>Type:', exc_type)
    print('<br>Value:', value)
    print('<br>Traceback:', tb)


def run_self_check():
    """打包后自检：不显示主窗口、不请求管理员权限，结果写入 selfcheck.log。"""
    import tempfile
    import traceback

    frozen = bool(getattr(sys, "frozen", False))
    base_dir = dirname(sys.executable) if frozen else abspath(dirname(__file__))
    log_path = os.path.join(base_dir, "selfcheck.log")
    try:
        log_file = open(log_path, "w", encoding="utf-8")
    except OSError:
        log_path = os.path.join(tempfile.gettempdir(), "smart_onmyoji_selfcheck.log")
        log_file = open(log_path, "w", encoding="utf-8")

    ok = True

    def record(message):
        # console=False 的 exe 里 sys.stdout 可能为 None，不能依赖 print
        log_file.write(str(message) + "\n")
        log_file.flush()

    try:
        record("SmartOnmyoji self-check")
        record("frozen=%s" % frozen)
        record("python=%s" % sys.version.split()[0])

        import cv2
        import numpy
        from PIL import __version__ as pillow_version
        record("cv2=%s" % cv2.__version__)
        record("numpy=%s" % numpy.__version__)
        record("Pillow=%s" % pillow_version)

        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv[:1] or ["smart_onmyoji_start"])

        icon_path = os.path.join(abspath(dirname(__file__)), "img", "logo.ico")
        icon = QIcon(icon_path)
        icon_ok = not icon.isNull()
        record("QIcon=%s -> %s" % (icon_path, "OK" if icon_ok else "EMPTY"))
        if not icon_ok:
            ok = False

        config_info = ReadConfigFile().read_config_ui_info()
        record("config.ini -> OK (%d fields)" % len(config_info))

        target_info = GetTargetPicInfo("御魂", "", compute_sift=False).get_target_info
        if target_info is None:
            record("templates -> FAILED")
            ok = False
        else:
            record("templates -> OK (%d images)" % len(target_info[4]))
    except Exception:
        ok = False
        record("EXCEPTION:\n" + traceback.format_exc())
    finally:
        record("RESULT: " + ("OK" if ok else "FAILED"))
        log_file.close()
    return 0 if ok else 1


if __name__ == '__main__':

    if '--self-check' in sys.argv:
        sys.exit(run_self_check())

    if windll.shell32.IsUserAnAdmin():  # 是否以管理员身份运行
        sys.excepthook = except_out_config  # 错误信息输出

        app = QApplication(sys.argv)
        # 设置主题样式
        # 如需主题样式：pip install qt-material，恢复顶部 import 后取消下一行注释
        # apply_stylesheet(app,theme='light_amber.xml',invert_secondary=True)
        # 加载配置文件参数
        config_ini = ReadConfigFile()
        default_info = config_ini.read_config_ui_info()
        target_file_name = config_ini.read_config_target_path_files_name()
        myWindow = MainWindow(default_info, target_file_name)
        myWindow.setWindowTitle(now_tag)  # 设置窗口标题
        myWindow.show()
        sys.exit(app.exec_())
    else:
        windll.shell32.ShellExecuteW(None, "runas", sys.executable, __file__, None, 1)  # 调起UAC以管理员身份重新执行
        sys.exit(0)
