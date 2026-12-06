# -*- coding: utf-8 -*-
# @Link    : https://github.com/aicezam/SmartOnmyoji
# @Version : Python3.7.6
# @MIT License Copyright (c) 2022 ACE

from configparser import ConfigParser
import os
from os.path import abspath, dirname, exists

# other_setting 按 config.ini 的 mtime_ns 缓存：匹配周期内 DoClick/HandleSet
# 每次构造都会读取，避免重复解析整个配置文件；文件改动后自动刷新。
_OTHER_SETTING_CACHE = None
_OTHER_SETTING_CACHE_MTIME = None


def _invalidate_other_setting_cache():
    """写盘后调用：丢弃 other_setting 缓存，下次读取重新解析"""
    global _OTHER_SETTING_CACHE, _OTHER_SETTING_CACHE_MTIME
    _OTHER_SETTING_CACHE = None
    _OTHER_SETTING_CACHE_MTIME = None


class ReadConfigFile:
    def __init__(self):
        super(ReadConfigFile, self).__init__()
        self.file_path = abspath(dirname(dirname(__file__))) + r'/modules/config.ini'  # 获取配置文件的绝对路径

    def read_config_ui_info(self):
        config_ini = ConfigParser(interpolation=None)

        # 校验文件是否存在
        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")

        config_ini.read(self.file_path, encoding="utf-8-sig")  # 读配置文件

        # 读取confing.ini的参数
        connect_mod = config_ini.get('ui_info', 'connect_mod')
        # 兼容旧配置：旧版界面/配置写的是“Windows程序窗体”，统一为新值
        if connect_mod == "Windows程序窗体":
            connect_mod = "Windows程序"
        target_path_mode = config_ini.get('ui_info', 'target_path_mode')
        handle_title = config_ini.get('ui_info', 'handle_title')
        click_deviation = int(config_ini.get('ui_info', 'click_deviation'))
        interval_seconds = float(config_ini.get('ui_info', 'interval_seconds'))
        loop_min = float(config_ini.get('ui_info', 'loop_min'))
        img_compress_val = float(config_ini.get('ui_info', 'img_compress_val'))
        match_method = config_ini.get('ui_info', 'match_method')
        run_mode = config_ini.get('ui_info', 'run_mode')
        custom_target_path = config_ini.get('ui_info', 'custom_target_path')
        process_num = config_ini.get('ui_info', 'process_num')
        handle_num = config_ini.get('ui_info', 'handle_num')
        if_end = config_ini.get('ui_info', 'if_end')
        debug_status = self.str_to_bool(config_ini.get('ui_info', 'debug_status'))
        set_priority_status = self.str_to_bool(config_ini.get('ui_info', 'set_priority_status'))
        interval_seconds_max = float(config_ini.get('ui_info', 'interval_seconds_max'))
        screen_scale_rate = config_ini.get('other_setting', 'screen_scale_rate')
        times_mode = config_ini.get('ui_info', 'times_mode')
        custom_mark_image = config_ini.get(
            'ui_info', 'custom_mark_image', fallback=''
        )

        return [connect_mod, target_path_mode, handle_title, click_deviation, interval_seconds, loop_min,
                img_compress_val, match_method, run_mode, custom_target_path, process_num, handle_num, if_end,
                debug_status, set_priority_status, interval_seconds_max, screen_scale_rate, times_mode,
                custom_mark_image]

    def read_config_target_path_files_name(self):
        config_ini = ConfigParser(interpolation=None)

        # 校验文件是否存在
        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")

        config_ini.read(self.file_path, encoding="utf-8-sig")  # 读配置文件

        # 读取confing.ini的参数
        file_name_0 = config_ini.get('target_path_files_name', 'file_name_0')
        file_name_1 = config_ini.get('target_path_files_name', 'file_name_1')
        file_name_2 = config_ini.get('target_path_files_name', 'file_name_2')
        file_name_3 = config_ini.get('target_path_files_name', 'file_name_3')
        file_name_4 = config_ini.get('target_path_files_name', 'file_name_4')
        file_name_5 = config_ini.get('target_path_files_name', 'file_name_5')
        file_name_6 = config_ini.get('target_path_files_name', 'file_name_6')

        target_file_name_list = [file_name_0.split(","), file_name_1.split(","), file_name_2.split(","),
                                 file_name_3.split(","), file_name_4.split(","), file_name_5.split(","),
                                 file_name_6.split(","),
                                 ]

        return target_file_name_list

    def read_config_other_setting(self):
        global _OTHER_SETTING_CACHE, _OTHER_SETTING_CACHE_MTIME

        # 校验文件是否存在
        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")

        try:
            file_mtime = os.stat(self.file_path).st_mtime_ns
        except OSError:
            file_mtime = None
        cache_key = (os.path.normcase(os.path.abspath(self.file_path)), file_mtime)
        if _OTHER_SETTING_CACHE is not None and cache_key == _OTHER_SETTING_CACHE_MTIME:
            return list(_OTHER_SETTING_CACHE)

        config_ini = ConfigParser(interpolation=None)

        config_ini.read(self.file_path, encoding="utf-8-sig")  # 读配置文件

        # 读取confing.ini的参数
        save_ui_info_in_config = self.str_to_bool(config_ini.get('other_setting', 'save_ui_info_in_config'))
        playtime_warming_status = self.str_to_bool(config_ini.get('other_setting', 'playtime_warming_status'))
        success_times_warming_status = self.str_to_bool(config_ini.get('other_setting', 'success_times_warming_status'))
        success_times_warming_times = config_ini.get('other_setting', 'success_times_warming_times')
        success_times_warming_waiting_seconds = config_ini.get('other_setting', 'success_times_warming_waiting_seconds')
        debug_status_show_pics = self.str_to_bool(config_ini.get('other_setting', 'debug_status_show_pics'))
        set_priority_num = config_ini.get('other_setting', 'set_priority_num')
        play_sound_status = self.str_to_bool(config_ini.get('other_setting', 'play_sound_status'))
        adb_wifi_status = self.str_to_bool(config_ini.get('other_setting', 'adb_wifi_status'))
        adb_wifi_ip = config_ini.get('other_setting', 'adb_wifi_ip')
        ex_click = config_ini.get('other_setting', 'ex_click')
        screen_scale_rate = config_ini.get('other_setting', 'screen_scale_rate')
        if_match_then_stop = self.str_to_bool(config_ini.get('other_setting', 'if_match_then_stop'))
        stop_target_img_name = config_ini.get('other_setting', 'stop_target_img_name')
        if_match_5times_stop = self.str_to_bool(config_ini.get('other_setting', 'if_match_5times_stop'))
        save_click_log = self.str_to_bool(config_ini.get('other_setting', 'save_click_log'))
        target_deviation = int(config_ini.get('other_setting', 'target_deviation'))
        success_match_then_wait = config_ini.get('other_setting', 'success_match_then_wait')

        other_setting = [save_ui_info_in_config, playtime_warming_status, success_times_warming_status,
                         success_times_warming_times, success_times_warming_waiting_seconds.split(","),
                         debug_status_show_pics, set_priority_num, play_sound_status, adb_wifi_status, adb_wifi_ip,
                         ex_click, screen_scale_rate, if_match_then_stop, stop_target_img_name.split(","),
                         if_match_5times_stop, save_click_log, target_deviation, success_match_then_wait.split(",")]

        # 调用方均为只读，缓存供匹配周期内的高频读取复用
        _OTHER_SETTING_CACHE = other_setting
        _OTHER_SETTING_CACHE_MTIME = cache_key
        return list(other_setting)

    def read_multi_open_info(self):
        """读取“程序多开”配置：[multi_open] program_path / instance_count / interval_seconds / use_v5 / v5_path"""
        config_ini = ConfigParser(interpolation=None)

        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")

        config_ini.read(self.file_path, encoding="utf-8-sig")
        if not config_ini.has_section("multi_open"):
            return "", 2, 3.0, False, ""

        program_path = config_ini.get("multi_open", "program_path", fallback="")
        try:
            instance_count = config_ini.getint("multi_open", "instance_count", fallback=2)
        except ValueError:
            instance_count = 2
        instance_count = max(1, min(50, instance_count))

        try:
            interval_seconds = config_ini.getfloat(
                "multi_open", "interval_seconds", fallback=3.0
            )
        except ValueError:
            interval_seconds = 3.0
        interval_seconds = max(0.1, min(600.0, interval_seconds))

        try:
            use_v5 = config_ini.getboolean("multi_open", "use_v5", fallback=False)
        except ValueError:
            use_v5 = False
        v5_path = config_ini.get("multi_open", "v5_path", fallback="")
        return program_path, instance_count, interval_seconds, use_v5, v5_path

    def writ_config_multi_open(
        self,
        program_path,
        instance_count,
        interval_seconds=3.0,
        use_v5=False,
        v5_path="",
    ):
        """保存“程序多开”配置，保留其他 section 的注释；清理已废弃的 isolate 键"""
        config_ini = ConfigParser(
            comment_prefixes='/', allow_no_value=True, interpolation=None
        )

        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")

        config_ini.read(self.file_path, encoding="utf-8-sig")
        if not config_ini.has_section("multi_open"):
            config_ini.add_section("multi_open")
        config_ini.remove_option("multi_open", "isolate")  # 隔离运行已移除
        config_ini.set("multi_open", "program_path", str(program_path or ""))
        config_ini.set(
            "multi_open", "instance_count", str(max(1, min(50, int(instance_count))))
        )
        config_ini.set(
            "multi_open",
            "interval_seconds",
            str(max(0.1, min(600.0, float(interval_seconds)))),
        )
        config_ini.set("multi_open", "use_v5", "True" if use_v5 else "False")
        config_ini.set("multi_open", "v5_path", str(v5_path or ""))
        with open(self.file_path, 'w', encoding="utf-8-sig") as config_file:
            config_ini.write(config_file)
        _invalidate_other_setting_cache()

    def read_theme_settings(self):
        """读取主题、背景与外观设置；缺失键回退默认值（向后兼容旧配置）。"""
        config_ini = ConfigParser(interpolation=None)
        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")
        config_ini.read(self.file_path, encoding="utf-8-sig")
        theme_name = config_ini.get("theme", "preset", fallback="light")
        background_image = config_ini.get(
            "theme", "background_image", fallback=""
        )
        try:
            background_opacity = config_ini.getint(
                "theme", "background_opacity", fallback=35
            )
        except ValueError:
            background_opacity = 35
        background_opacity = max(0, min(100, background_opacity))
        background_mode = config_ini.get("theme", "background_mode", fallback="crop")
        if background_mode not in ("crop", "stretch", "fit"):
            background_mode = "crop"
        try:
            background_blur = config_ini.getint(
                "theme", "background_blur", fallback=0
            )
        except ValueError:
            background_blur = 0
        try:
            background_darken = config_ini.getint(
                "theme", "background_darken", fallback=0
            )
        except ValueError:
            background_darken = 0
        accent_override = config_ini.get("theme", "accent_override", fallback="")
        font_family = config_ini.get(
            "theme", "font_family", fallback="Microsoft YaHei"
        )
        try:
            font_size = config_ini.getint("theme", "font_size", fallback=10)
        except ValueError:
            font_size = 10
        try:
            radius = config_ini.getint("theme", "radius", fallback=6)
        except ValueError:
            radius = 6
        auto_enable = config_ini.getboolean(
            "theme", "auto_switch_enabled", fallback=False
        )
        day_theme = config_ini.get("theme", "auto_day_theme", fallback="light")
        night_theme = config_ini.get("theme", "auto_night_theme", fallback="dark")
        day_time = config_ini.get("theme", "auto_day_time", fallback="07:00")
        night_time = config_ini.get("theme", "auto_night_time", fallback="19:00")
        return {
            "theme_name": theme_name,
            "background_image": background_image,
            "background_opacity": background_opacity,
            "background_mode": background_mode,
            "background_blur": max(0, min(100, background_blur)),
            "background_darken": max(0, min(100, background_darken)),
            "accent_override": accent_override,
            "font_family": font_family,
            "font_size": max(8, min(15, font_size)),
            "radius": max(0, min(18, radius)),
            "auto_enable": bool(auto_enable),
            "auto_day_theme": day_theme,
            "auto_night_theme": night_theme,
            "auto_day_time": day_time,
            "auto_night_time": night_time,
        }

    def write_theme_settings(
        self,
        theme_name,
        background_image="",
        background_opacity=35,
        background_mode="crop",
        background_blur=0,
        background_darken=0,
        accent_override="",
        font_family="Microsoft YaHei",
        font_size=10,
        radius=6,
        auto_enable=False,
        auto_day_theme="light",
        auto_night_theme="dark",
        auto_day_time="07:00",
        auto_night_time="19:00",
    ):
        """保存主题设置，不改动其他配置项。"""
        config_ini = ConfigParser(
            comment_prefixes='/', allow_no_value=True, interpolation=None
        )
        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")
        config_ini.read(self.file_path, encoding="utf-8-sig")
        if not config_ini.has_section("theme"):
            config_ini.add_section("theme")
        config_ini.set("theme", "preset", str(theme_name or "light"))
        config_ini.set(
            "theme", "background_image", str(background_image or "")
        )
        config_ini.set(
            "theme",
            "background_opacity",
            str(max(0, min(100, int(background_opacity)))),
        )
        config_ini.set(
            "theme",
            "background_mode",
            str(background_mode if background_mode in ("crop", "stretch", "fit") else "crop"),
        )
        config_ini.set(
            "theme",
            "background_blur",
            str(max(0, min(100, int(background_blur)))),
        )
        config_ini.set(
            "theme",
            "background_darken",
            str(max(0, min(100, int(background_darken)))),
        )
        config_ini.set("theme", "accent_override", str(accent_override or ""))
        config_ini.set("theme", "font_family", str(font_family or "Microsoft YaHei"))
        config_ini.set(
            "theme", "font_size", str(max(8, min(15, int(font_size))))
        )
        config_ini.set("theme", "radius", str(max(0, min(18, int(radius)))))
        config_ini.set(
            "theme", "auto_switch_enabled", "True" if auto_enable else "False"
        )
        config_ini.set("theme", "auto_day_theme", str(auto_day_theme or "light"))
        config_ini.set(
            "theme", "auto_night_theme", str(auto_night_theme or "dark")
        )
        config_ini.set("theme", "auto_day_time", str(auto_day_time or "07:00"))
        config_ini.set(
            "theme", "auto_night_time", str(auto_night_time or "19:00")
        )
        with open(self.file_path, "w", encoding="utf-8-sig") as config_file:
            config_ini.write(config_file)
        _invalidate_other_setting_cache()

    def writ_config_ui_info(self, info):
        config_ini = ConfigParser(comment_prefixes='/', allow_no_value=True, interpolation=None)  # 保留注释

        # 校验文件是否存在
        if not exists(self.file_path):
            raise FileNotFoundError("配置文件不存在！")

        # 先把所有参数转为str格式，否则写入会报错
        for i in range(len(info)):
            info[i] = str(info[i])

        config_ini.read(self.file_path, encoding="utf-8-sig")  # 读配置文件

        # 写入confing.ini的参数
        config_ini.set("ui_info", "connect_mod", info[0])
        config_ini.set("ui_info", "target_path_mode", info[1])
        config_ini.set("ui_info", "handle_title", info[2])
        config_ini.set("ui_info", "click_deviation", info[3])
        config_ini.set("ui_info", "interval_seconds", info[4])
        config_ini.set("ui_info", "loop_min", info[5])
        config_ini.set("ui_info", "img_compress_val", info[6])
        config_ini.set("ui_info", "match_method", info[7])
        config_ini.set("ui_info", "run_mode", info[8])
        config_ini.set("ui_info", "custom_target_path", info[9])
        config_ini.set("ui_info", "process_num", info[10])
        config_ini.set("ui_info", "handle_num", info[11])
        config_ini.set("ui_info", "if_end", info[12])
        config_ini.set("ui_info", "debug_status", info[13])
        config_ini.set("ui_info", "set_priority_status", info[14])
        config_ini.set("ui_info", "interval_seconds_max", info[15])
        config_ini.set("other_setting", "screen_scale_rate", info[16])
        config_ini.set("ui_info", "times_mode", info[17])
        config_ini.set("ui_info", "custom_mark_image", info[18])
        for option in (
            "temporary_target_mode",
            "temporary_rounds",
            "temporary_custom_target_path",
            "temporary_trigger_image",
            "temporary_custom_mark_image",
        ):
            config_ini.remove_option("ui_info", option)

        # 写入文件（保留 UTF-8 BOM，避免 Windows 记事本等工具误判编码）
        with open(self.file_path, 'w', encoding="utf-8-sig") as config_file:
            config_ini.write(config_file)
        _invalidate_other_setting_cache()

    @staticmethod
    def str_to_bool(str_val):
        return True if str_val.lower() == 'true' else False

# rc = ReadConfigFile()  # 实例化
#
# info_r = rc.read_config_ui_info()  # 读参数
# print(info_r)
#
# # info_w = ['0', '1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12', '13', '14']
# info_w = ['Windows程序', '御魂', '阴阳师-网易游戏', 35, 5.0, 90.0, 1.0, '模板匹配', '正常-可后台', None, '单开', 0, '不执行任何操作', False, True]
#
# rc.writ_config_ui_info(info_w)  # 写参数


# rc = ReadConfigFile()
# file_name = rc.read_config_target_path_files_name()
# print(file_name)
