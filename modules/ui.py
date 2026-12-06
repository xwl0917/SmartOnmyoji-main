# -*- coding: utf-8 -*-
"""
SmartOnmyoji 主窗口 UI（重构版 + 控件尺寸放大）

基于 pyuic5 生成的 qt.ui 结果重构，主要改动：
  1. 抛弃 setGeometry 绝对定位，全部改用布局管理器；
  2. 修复底部 btn_start / btn_pause / btn_resume 相互重叠的问题；
  3. 窗口不再强制固定尺寸，支持缩放，日志区自适应；
  4. 控件初始可见性显式设置；
  5. 统一 QSS 放大按钮、输入框、单选框、标签等控件；
  6. 同步放大窗口与布局间距，避免放大后拥挤；
  7. objectName 与信号槽保持与原文件一致，外部逻辑无需改动。

注意：本文件若需继续用 Qt Designer 维护，请同步回 .ui，否则会被 pyuic5 覆盖。
"""

import json
import math
import os
import random
import re
from datetime import datetime

from PyQt5 import QtCore, QtGui, QtWidgets

from modules.ModuleFlowBody import FlowBodyEditor


_THEME_PALETTES = {
    "light": {
        "BASE": "#f4f6fa",
        "SURFACE": "rgba(255,255,255,190)",
        "INPUT": "#ffffff",
        "SURFACE_ALT": "rgba(247,249,252,195)",
        "HEADER": "rgba(241,244,248,230)",
        "TEXT": "#263445",
        "MUTED": "#4a5568",
        "BORDER": "#dce3ed",
        "FOCUS": "#5b8def",
        "ACCENT": "#3978d4",
        "ACCENT_HOVER": "#2e69bf",
        "ACCENT_PRESSED": "#dce8fb",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(220,233,251,238)",
        "SELECT_TEXT": "#1f3f6e",
        "DANGER_BG": "rgba(255,247,246,240)",
        "DANGER_BORDER": "#edc8c4",
        "DANGER_TEXT": "#a33a3a",
        "TOOLTIP": "#334155",
    },
    "dark": {
        "BASE": "#17212f",
        "SURFACE": "rgba(31,41,55,198)",
        "INPUT": "#202b3a",
        "SURFACE_ALT": "rgba(39,52,73,202)",
        "HEADER": "rgba(46,60,79,232)",
        "TEXT": "#e5eaf1",
        "MUTED": "#b8c2d0",
        "BORDER": "#4b5a6d",
        "FOCUS": "#7db1ff",
        "ACCENT": "#4c8ee8",
        "ACCENT_HOVER": "#397bd0",
        "ACCENT_PRESSED": "#294a70",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(57,107,169,210)",
        "SELECT_TEXT": "#ffffff",
        "DANGER_BG": "rgba(83,39,45,238)",
        "DANGER_BORDER": "#7f4850",
        "DANGER_TEXT": "#ffc3c3",
        "TOOLTIP": "#111827",
    },
    "mint": {
        "BASE": "#eef8f5",
        "SURFACE": "rgba(255,255,255,190)",
        "INPUT": "#ffffff",
        "SURFACE_ALT": "rgba(243,250,247,195)",
        "HEADER": "rgba(233,245,240,230)",
        "TEXT": "#234137",
        "MUTED": "#4d7062",
        "BORDER": "#cddfd8",
        "FOCUS": "#35a589",
        "ACCENT": "#23856e",
        "ACCENT_HOVER": "#1c705d",
        "ACCENT_PRESSED": "#d2eee5",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(212,238,229,238)",
        "SELECT_TEXT": "#174f42",
        "DANGER_BG": "rgba(255,247,246,240)",
        "DANGER_BORDER": "#edc8c4",
        "DANGER_TEXT": "#a33a3a",
        "TOOLTIP": "#244a40",
    },
    "sakura": {
        "BASE": "#fff5f8",
        "SURFACE": "rgba(255,255,255,192)",
        "INPUT": "#ffffff",
        "SURFACE_ALT": "rgba(255,247,250,198)",
        "HEADER": "rgba(250,237,243,232)",
        "TEXT": "#49333e",
        "MUTED": "#806170",
        "BORDER": "#ead5df",
        "FOCUS": "#d8799e",
        "ACCENT": "#c65782",
        "ACCENT_HOVER": "#ab416a",
        "ACCENT_PRESSED": "#f5dce7",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(245,220,231,242)",
        "SELECT_TEXT": "#71334e",
        "DANGER_BG": "rgba(255,247,246,240)",
        "DANGER_BORDER": "#edc8c4",
        "DANGER_TEXT": "#a33a3a",
        "TOOLTIP": "#563747",
    },
    "gold": {
        "BASE": "#1c1a14",
        "SURFACE": "rgba(43,39,28,198)",
        "INPUT": "#2e2a1f",
        "SURFACE_ALT": "rgba(54,48,34,202)",
        "HEADER": "rgba(64,57,40,232)",
        "TEXT": "#f0e6d2",
        "MUTED": "#c8bda0",
        "BORDER": "#5a5140",
        "FOCUS": "#e6c56b",
        "ACCENT": "#d4a94e",
        "ACCENT_HOVER": "#c09540",
        "ACCENT_PRESSED": "#5a4a26",
        "ACCENT_TEXT": "#2b2410",
        "SELECT": "rgba(212,169,78,190)",
        "SELECT_TEXT": "#2b2410",
        "DANGER_BG": "rgba(90,39,39,238)",
        "DANGER_BORDER": "#8a5a50",
        "DANGER_TEXT": "#ffc3c3",
        "TOOLTIP": "#14120c",
    },
    "ocean": {
        "BASE": "#eef5fb",
        "SURFACE": "rgba(255,255,255,190)",
        "INPUT": "#ffffff",
        "SURFACE_ALT": "rgba(240,248,254,195)",
        "HEADER": "rgba(228,240,250,230)",
        "TEXT": "#1f3a52",
        "MUTED": "#4e6e8a",
        "BORDER": "#cadfec",
        "FOCUS": "#2f8fc9",
        "ACCENT": "#2286c5",
        "ACCENT_HOVER": "#1c72a8",
        "ACCENT_PRESSED": "#d3e8f6",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(205,233,248,238)",
        "SELECT_TEXT": "#124a6e",
        "DANGER_BG": "rgba(255,247,246,240)",
        "DANGER_BORDER": "#edc8c4",
        "DANGER_TEXT": "#a33a3a",
        "TOOLTIP": "#173a52",
    },
    "grape": {
        "BASE": "#f6f2fb",
        "SURFACE": "rgba(255,255,255,190)",
        "INPUT": "#ffffff",
        "SURFACE_ALT": "rgba(248,244,253,195)",
        "HEADER": "rgba(240,234,250,230)",
        "TEXT": "#3a2c52",
        "MUTED": "#6e5f8a",
        "BORDER": "#ddd2ee",
        "FOCUS": "#8e5bd0",
        "ACCENT": "#7d4bc4",
        "ACCENT_HOVER": "#6939ab",
        "ACCENT_PRESSED": "#e4d8f6",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(226,212,246,238)",
        "SELECT_TEXT": "#3f2370",
        "DANGER_BG": "rgba(255,247,246,240)",
        "DANGER_BORDER": "#edc8c4",
        "DANGER_TEXT": "#a33a3a",
        "TOOLTIP": "#33254a",
    },
    "ink": {
        "BASE": "#f2f3f5",
        "SURFACE": "rgba(255,255,255,190)",
        "INPUT": "#ffffff",
        "SURFACE_ALT": "rgba(245,246,248,195)",
        "HEADER": "rgba(235,237,240,230)",
        "TEXT": "#2c3138",
        "MUTED": "#5c646e",
        "BORDER": "#d8dce2",
        "FOCUS": "#4a5560",
        "ACCENT": "#3d4854",
        "ACCENT_HOVER": "#2f3944",
        "ACCENT_PRESSED": "#dde2e8",
        "ACCENT_TEXT": "#ffffff",
        "SELECT": "rgba(214,222,230,238)",
        "SELECT_TEXT": "#232a32",
        "DANGER_BG": "rgba(255,247,246,240)",
        "DANGER_BORDER": "#edc8c4",
        "DANGER_TEXT": "#a33a3a",
        "TOOLTIP": "#2c3138",
    },
}

_PALETTE_KEYS = (
    "BASE", "SURFACE", "INPUT", "SURFACE_ALT", "HEADER", "TEXT", "MUTED",
    "BORDER", "FOCUS", "ACCENT", "ACCENT_HOVER", "ACCENT_PRESSED",
    "ACCENT_TEXT", "SELECT", "SELECT_TEXT", "DANGER_BG", "DANGER_BORDER",
    "DANGER_TEXT", "TOOLTIP",
)


def _qcolor_safe(color):
    c = QtGui.QColor(color)
    return c if c.isValid() else QtGui.QColor("#9e6c4a")


def _resolve_theme_key(key):
    """把带 custom: 前缀的自定义主题键解析为调色板；未知键回退 light。"""
    if key in _THEME_PALETTES:
        return _THEME_PALETTES[key]
    if key.startswith("custom:"):
        custom = _load_custom_themes().get(key)
        if custom:
            return dict(custom)
    return _THEME_PALETTES["light"]


def _load_custom_themes():
    path = _custom_themes_path()
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return {}
    palettes = {}
    if isinstance(data, dict):
        for key, palette in data.items():
            if not key.startswith("custom:"):
                continue
            if isinstance(palette, dict) and _validate_palette(palette):
                palettes[key] = {name: str(palette[name]) for name in _PALETTE_KEYS}
    return palettes


def _save_custom_themes(palettes):
    path = _custom_themes_path()
    data = {}
    for key, palette in (palettes or {}).items():
        if key.startswith("custom:") and _validate_palette(palette):
            data[key] = {name: palette[name] for name in _PALETTE_KEYS}
    try:
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(data, handle, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False


def _custom_themes_path():
    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "custom_themes.json"
    )


_RGBA_PATTERN = re.compile(
    r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)"
)


def _validate_palette(palette):
    if not isinstance(palette, dict):
        return False
    for key in _PALETTE_KEYS:
        value = palette.get(key)
        if not isinstance(value, str) or not value.strip():
            return False
        value = value.strip()
        if value.lower().startswith("rgba("):
            match = _RGBA_PATTERN.match(value)
            if not match:
                return False
            if any(
                int(part) > 255 for part in match.groups()
            ):
                return False
        elif not QtGui.QColor(value).isValid():
            return False
    return True


def _lightness_shifted(color, delta):
    """HSL 亮度偏移：delta>0 提亮、delta<0 压暗，结果夹在原色与纯白/纯黑之间。"""
    c = _qcolor_safe(color)
    h, s, l, _ = c.getHslF()
    if delta >= 0:
        l = l + (1.0 - l) * delta
    else:
        l = l * (1.0 + delta)
    return QtGui.QColor.fromHslF(
        h,
        max(0.0, min(1.0, s)),
        max(0.0, min(1.0, l)),
    )


def _shaded(color, factor):
    """线性压暗，factor 为保留亮度比例（0~1）。"""
    c = _qcolor_safe(color)
    return QtGui.QColor(
        max(0, min(255, int(c.red() * factor))),
        max(0, min(255, int(c.green() * factor))),
        max(0, min(255, int(c.blue() * factor))),
    )


def _pick_font_family(family, fallback="Microsoft YaHei"):
    if family in _FONT_FAMILY_CHOICES:
        return family
    return fallback


def _pick_font_size(value, default=10):
    try:
        size = int(value)
    except (TypeError, ValueError):
        return default
    return max(8, min(15, size))


def _pick_radius(value, default=6):
    try:
        radius = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, min(18, radius))


def _pick_mode(value, default="crop"):
    return value if value in _BG_MODES else default


def _pick_bg_intensity(value, default=40):
    try:
        intensity = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, min(100, intensity))


_THEME_LABELS = {
    "light": "清新浅色",
    "dark": "深色夜间",
    "mint": "薄荷绿",
    "sakura": "樱花粉",
    "gold": "鎏金夜（阴阳师）",
    "ocean": "海洋蓝",
    "grape": "葡萄紫",
    "ink": "水墨灰",
}

_FONT_FAMILY_CHOICES = ("Microsoft YaHei", "SimSun", "KaiTi", "SimHei")
_BG_MODES = ("crop", "stretch", "fit")
_BG_MODE_LABELS = {
    "crop": "裁剪铺满",
    "stretch": "拉伸铺满",
    "fit": "完整显示",
}
_LIGHT_THEME_KEYS = ("light", "mint", "sakura", "ocean", "grape", "ink")
_DARK_THEME_KEYS = ("dark", "gold")
# 自定义主题的展示名后缀（combo 里区分内置与自定义主题）
_CUSTOM_THEME_SUFFIX = "（自定义）"
_CUSTOM_EXPORT_MARKER = "__smartonmyoji_theme_export__"


class _ThemeBackgroundWidget(QtWidgets.QWidget):
    def __init__(self, parent=None):
        super(_ThemeBackgroundWidget, self).__init__(parent)
        self._background_pixmap = QtGui.QPixmap()
        self._background_path = ""
        self._background_opacity = 0.35
        self._background_mode = "crop"
        self._background_blur = 0
        self._background_darken = 0
        self._scaled_background = QtGui.QPixmap()
        self._source_rect = QtCore.QRect()
        self._target_rect = QtCore.QRect()
        self._blur_cache_key = None
        self._blurred_pixmap = QtGui.QPixmap()
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)

    def set_theme_background(self, image_path, opacity, mode="crop", blur=0, darken=0):
        image_path = str(image_path or "")
        mode = mode if mode in _BG_MODES else "crop"
        blur = max(0, min(100, int(blur or 0)))
        darken = max(0, min(100, int(darken or 0)))
        mode_changed = mode != self._background_mode
        needs_resize = image_path != self._background_path
        if needs_resize:
            pixmap = QtGui.QPixmap()
            if image_path:
                pixmap = QtGui.QPixmap(image_path)
                if pixmap.isNull():
                    raise ValueError("无法读取背景图片：%s" % image_path)
            self._background_pixmap = pixmap
            self._background_path = image_path
        self._background_mode = mode
        if blur != self._background_blur:
            self._background_blur = blur
            needs_resize = True
        self._background_darken = darken
        self._background_opacity = max(0, min(100, int(opacity))) / 100.0
        if needs_resize or mode_changed:
            self._resize_background()
        self.update()

    def resizeEvent(self, event):
        super(_ThemeBackgroundWidget, self).resizeEvent(event)
        self._resize_background()

    def _blur_factor(self):
        # 模糊百分比 -> 下采样倍率，倍率越大越模糊
        return 2 + self._background_blur

    def _resize_background(self):
        if self._background_pixmap.isNull() or self.width() <= 0 or self.height() <= 0:
            self._scaled_background = QtGui.QPixmap()
            self._source_rect = QtCore.QRect()
            self._target_rect = QtCore.QRect()
            return
        size = self.size()
        cache_key = (
            self._background_path,
            self._background_blur,
            size.width(),
            size.height(),
        )
        base = self._background_pixmap
        if cache_key != self._blur_cache_key:
            self._blur_cache_key = cache_key
            if self._background_blur > 0:
                # 下采样再放大，近似高斯模糊，避免每帧实时卷积
                factor = self._blur_factor()
                small = base.scaled(
                    max(1, base.width() // factor),
                    max(1, base.height() // factor),
                    QtCore.Qt.IgnoreAspectRatio,
                    QtCore.Qt.SmoothTransformation,
                )
                self._blurred_pixmap = small.scaled(
                    base.size(),
                    QtCore.Qt.IgnoreAspectRatio,
                    QtCore.Qt.SmoothTransformation,
                )
            else:
                self._blurred_pixmap = QtGui.QPixmap()
        base = (
            self._blurred_pixmap
            if self._background_blur > 0
            else self._background_pixmap
        )

        if self._background_mode == "stretch":
            self._scaled_background = base.scaled(
                size, QtCore.Qt.IgnoreAspectRatio, QtCore.Qt.SmoothTransformation
            )
            self._source_rect = QtCore.QRect(self._scaled_background.rect())
            self._target_rect = QtCore.QRect(self.rect())
        elif self._background_mode == "fit":
            self._scaled_background = base.scaled(
                size, QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation
            )
            scaled = self._scaled_background
            x = max(0, (self.width() - scaled.width()) // 2)
            y = max(0, (self.height() - scaled.height()) // 2)
            self._source_rect = QtCore.QRect(scaled.rect())
            self._target_rect = QtCore.QRect(x, y, scaled.width(), scaled.height())
        else:  # crop：等比放大铺满后居中裁剪
            self._scaled_background = base.scaled(
                size,
                QtCore.Qt.KeepAspectRatioByExpanding,
                QtCore.Qt.SmoothTransformation,
            )
            scaled = self._scaled_background
            source_x = max(0, (scaled.width() - self.width()) // 2)
            source_y = max(0, (scaled.height() - self.height()) // 2)
            self._source_rect = QtCore.QRect(
                source_x, source_y, self.width(), self.height()
            )
            self._target_rect = QtCore.QRect(self.rect())

    def paintEvent(self, event):
        super(_ThemeBackgroundWidget, self).paintEvent(event)
        if (
            self._scaled_background.isNull()
            or self._background_opacity <= 0
        ):
            return

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform, True)
        painter.setOpacity(self._background_opacity)
        painter.drawPixmap(
            self._target_rect, self._scaled_background, self._source_rect
        )
        if self._background_darken > 0:
            painter.setOpacity(self._background_darken / 100.0)
            painter.fillRect(self.rect(), QtGui.QColor(0, 0, 0))


class Ui_MainWindow(object):
    """主窗口 UI 类，仅负责界面搭建。"""

    # ================================================================== #
    #  对外入口
    # ================================================================== #
    def setupUi(self, MainWindow):
        self._theme_name = "light"
        self._applied_theme_name = None
        self._applied_with_background = None
        self._applied_theme_signature = None
        self._background_image = ""
        self._background_opacity = 35
        self._background_mode = "crop"
        self._background_blur = 0
        self._background_darken = 0
        self._accent_override = ""
        self._font_family = "Microsoft YaHei"
        self._font_size = 10
        self._radius = 6
        self._theme_background_widgets = []
        self._setup_window(MainWindow)
        self._build_base_group()       # groupBox_2：基础设置
        self._build_flow_body_page()
        self._build_advanced_group()   # groupBox：高级设置
        self._build_theme_settings_page()
        self._build_left_panel()       # 左侧面板
        self._build_right_panel()      # 右侧面板（进度 + 日志）
        self._build_bottom_bar()       # 底部按钮条
        self._assemble(MainWindow)     # 组装到 centralwidget

        self._apply_style()            # 统一控件样式（放大）

        self.retranslateUi(MainWindow)
        self._connect_signals()
        self._apply_initial_state()

        QtCore.QMetaObject.connectSlotsByName(MainWindow)

    # ================================================================== #
    #  窗口与中央部件
    # ================================================================== #
    def _setup_window(self, MainWindow):
        MainWindow.setObjectName("MainWindow")
        MainWindow.resize(1040, 780)                                  # 放大窗口
        MainWindow.setMinimumSize(QtCore.QSize(960, 720))             # 放宽最小值
        MainWindow.setUnifiedTitleAndToolBarOnMac(False)

        # 全局字体（可选，与 QSS 叠加使用）
        font = QtGui.QFont("Microsoft YaHei", 10)
        MainWindow.setFont(font)

        self.centralwidget = _ThemeBackgroundWidget(MainWindow)
        self.centralwidget.setObjectName("centralwidget")
        self.centralwidget.setCursor(QtGui.QCursor(QtCore.Qt.ArrowCursor))

        MainWindow.setCentralWidget(self.centralwidget)

    # ================================================================== #
    #  基础设置：groupBox_2
    # ================================================================== #
    def _build_base_group(self):
        self.groupBox_2 = QtWidgets.QGroupBox()
        self.groupBox_2.setObjectName("groupBox_2")
        self.groupBox_2.setCheckable(False)

        layout = QtWidgets.QVBoxLayout(self.groupBox_2)
        layout.setContentsMargins(8, 16, 8, 10)
        layout.setSpacing(8)

        # ---- 程序多开（外部程序） ----------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_multi_open_path = QtWidgets.QLabel()
        self.label_multi_open_path.setObjectName("label_multi_open_path")
        row.addWidget(self.label_multi_open_path)

        self.multi_open_path = QtWidgets.QLineEdit()
        self.multi_open_path.setObjectName("multi_open_path")
        self.multi_open_path.setPlaceholderText("选择要运行的 .exe 程序")
        row.addWidget(self.multi_open_path, 1)

        self.btn_select_multi_open_path = QtWidgets.QPushButton()
        self.btn_select_multi_open_path.setObjectName("btn_select_multi_open_path")
        self.btn_select_multi_open_path.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.btn_select_multi_open_path)
        layout.addLayout(row)

        self.btn_multi_open = QtWidgets.QPushButton()
        self.btn_multi_open.setObjectName("btn_multi_open")
        self.btn_multi_open.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.btn_multi_open.setToolTip(
            "按设定数量运行 .exe 程序，每个间隔按界面设置；目标程序需自身支持多实例"
        )

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_multi_open_count = QtWidgets.QLabel()
        self.label_multi_open_count.setObjectName("label_multi_open_count")
        row.addWidget(self.label_multi_open_count)

        self.multi_open_count = QtWidgets.QSpinBox()
        self.multi_open_count.setObjectName("multi_open_count")
        self.multi_open_count.setMinimumSize(QtCore.QSize(70, 30))
        self.multi_open_count.setRange(1, 50)
        self.multi_open_count.setValue(2)
        row.addWidget(self.multi_open_count)

        self.label_multi_open_interval = QtWidgets.QLabel()
        self.label_multi_open_interval.setObjectName("label_multi_open_interval")
        row.addWidget(self.label_multi_open_interval)

        self.multi_open_interval = QtWidgets.QDoubleSpinBox()
        self.multi_open_interval.setObjectName("multi_open_interval")
        self.multi_open_interval.setMinimumSize(QtCore.QSize(90, 30))
        self.multi_open_interval.setRange(0.1, 600.0)
        self.multi_open_interval.setDecimals(1)
        self.multi_open_interval.setSingleStep(0.5)
        self.multi_open_interval.setValue(3.0)
        self.multi_open_interval.setSuffix("秒")
        row.addWidget(self.multi_open_interval)
        row.addStretch(1)
        row.addWidget(self.btn_multi_open)
        layout.addLayout(row)

        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.multi_open_use_v5 = QtWidgets.QCheckBox()
        self.multi_open_use_v5.setObjectName("multi_open_use_v5")
        self.multi_open_use_v5.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.multi_open_use_v5.setToolTip(
            "调用 V5 程序多开器实现 Hook 级隔离；仅支持 32 位目标程序"
        )
        row.addWidget(self.multi_open_use_v5)

        self.btn_select_v5_path = QtWidgets.QPushButton()
        self.btn_select_v5_path.setObjectName("btn_select_v5_path")
        self.btn_select_v5_path.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.btn_select_v5_path.setToolTip("选择 V5.exe")
        row.addWidget(self.btn_select_v5_path)
        row.addStretch(1)
        layout.addLayout(row)

        self.line_multi_open = QtWidgets.QFrame()
        self.line_multi_open.setObjectName("line_multi_open")
        self.line_multi_open.setFrameShape(QtWidgets.QFrame.HLine)
        self.line_multi_open.setFrameShadow(QtWidgets.QFrame.Sunken)
        layout.addWidget(self.line_multi_open)

        # ---- 行 1：匹配目标 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label = QtWidgets.QLabel()
        self.label.setObjectName("label")
        row.addWidget(self.label)

        self.rd_btn_windows_mod = QtWidgets.QRadioButton()
        self.rd_btn_windows_mod.setObjectName("rd_btn_windows_mod")
        self.rd_btn_windows_mod.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.rd_btn_windows_mod.setChecked(True)
        row.addWidget(self.rd_btn_windows_mod)

        self.rd_btn_android_adb = QtWidgets.QRadioButton()
        self.rd_btn_android_adb.setObjectName("rd_btn_android_adb")
        self.rd_btn_android_adb.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.rd_btn_android_adb)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 2：选择窗体 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_2 = QtWidgets.QLabel()
        self.label_2.setObjectName("label_2")
        row.addWidget(self.label_2)

        self.process_num_one = QtWidgets.QRadioButton()
        self.process_num_one.setObjectName("process_num_one")
        self.process_num_one.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.process_num_one.setChecked(True)
        row.addWidget(self.process_num_one)

        self.process_num_more = QtWidgets.QRadioButton()
        self.process_num_more.setObjectName("process_num_more")
        self.process_num_more.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.process_num_more)
        row.addStretch(1)
        layout.addLayout(row)

        self.process_num_button_group = QtWidgets.QButtonGroup(self.groupBox_2)
        self.process_num_button_group.setObjectName("process_num_button_group")
        self.process_num_button_group.addButton(self.process_num_one)
        self.process_num_button_group.addButton(self.process_num_more)

        # ---- 行 3：窗体标题/数量 + 获取窗体 ------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)

        # 用 QGridLayout 让两个 QLineEdit 同格重叠，靠 show/hide 切换
        self._handle_stack = QtWidgets.QWidget()
        stack_layout = QtWidgets.QGridLayout(self._handle_stack)
        stack_layout.setContentsMargins(0, 0, 0, 0)

        self.show_handle_title = QtWidgets.QLineEdit()
        self.show_handle_title.setObjectName("show_handle_title")
        self.show_handle_num = QtWidgets.QLineEdit()
        self.show_handle_num.setObjectName("show_handle_num")
        stack_layout.addWidget(self.show_handle_title, 0, 0)
        stack_layout.addWidget(self.show_handle_num, 0, 0)
        row.addWidget(self._handle_stack, 1)

        self.btn_select_handle = QtWidgets.QPushButton()
        self.btn_select_handle.setObjectName("btn_select_handle")
        self.btn_select_handle.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.btn_select_handle)
        layout.addLayout(row)

        # ---- 流程体开关 -------------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.flow_body_enabled = QtWidgets.QCheckBox()
        self.flow_body_enabled.setObjectName("flow_body_enabled")
        self.flow_body_enabled.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.flow_body_enabled.setChecked(False)
        self.flow_body_enabled.setToolTip(
            "开启后按当前目标目录保存的流程体规则执行；关闭时使用原有识图顺序。"
        )
        row.addWidget(self.flow_body_enabled)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 4：目标名称 + img 文件夹 ---------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_3 = QtWidgets.QLabel()
        self.label_3.setObjectName("label_3")
        row.addWidget(self.label_3)

        self.select_target_path_mode_combobox = QtWidgets.QComboBox()
        self.select_target_path_mode_combobox.setObjectName("select_target_path_mode_combobox")
        for _ in range(8):
            self.select_target_path_mode_combobox.addItem("")
        self.select_target_path_mode_combobox.setMinimumWidth(120)
        row.addWidget(self.select_target_path_mode_combobox, 1)

        self.targetpic_path_btn = QtWidgets.QPushButton()
        self.targetpic_path_btn.setObjectName("targetpic_path_btn")
        self.targetpic_path_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.targetpic_path_btn)
        layout.addLayout(row)

        # ---- 行 5：图片识别顺序 ------------------------------------ #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.image_order_label = QtWidgets.QLabel()
        self.image_order_label.setObjectName("image_order_label")
        row.addWidget(self.image_order_label)

        self.image_order_btn = QtWidgets.QPushButton()
        self.image_order_btn.setObjectName("image_order_btn")
        self.image_order_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.image_order_btn.setToolTip(
            "管理当前目标模板图片：识别顺序、采集、删除、自定义mark"
        )
        row.addWidget(self.image_order_btn)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 5：自定义路径 + 选择按钮 ---------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.show_target_path = QtWidgets.QLineEdit()
        self.show_target_path.setObjectName("show_target_path")
        self.show_target_path.setReadOnly(True)
        row.addWidget(self.show_target_path, 1)

        self.select_targetpic_path_btn = QtWidgets.QPushButton()
        self.select_targetpic_path_btn.setObjectName("select_targetpic_path_btn")
        self.select_targetpic_path_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.select_targetpic_path_btn)
        layout.addLayout(row)

        # ---- 自定义 mark 图片（状态持有者） ------------------------ #
        # mark 设置已整合进“模板图片管理”对话框；此下拉框不再加入布局，
        # 仅作为隐藏状态对象供配置读写与匹配线程读取（UI 参数第 18 项）。
        self.custom_mark_image = QtWidgets.QComboBox()
        self.custom_mark_image.setObjectName("custom_mark_image")
        self.custom_mark_image.addItem("")

        # ---- 行 6：进度计算方式 ------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_21 = QtWidgets.QLabel()
        self.label_21.setObjectName("label_21")
        row.addWidget(self.label_21)

        self.run_by_min = QtWidgets.QRadioButton()
        self.run_by_min.setObjectName("run_by_min")
        self.run_by_min.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.run_by_min.setChecked(True)
        row.addWidget(self.run_by_min)

        self.run_by_rounds = QtWidgets.QRadioButton()
        self.run_by_rounds.setObjectName("run_by_rounds")
        self.run_by_rounds.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.run_by_rounds)
        row.addStretch(1)
        layout.addLayout(row)

        self.times_mode_button_group = QtWidgets.QButtonGroup(self.groupBox_2)
        self.times_mode_button_group.setObjectName("times_mode_button_group")
        self.times_mode_button_group.addButton(self.run_by_min)
        self.times_mode_button_group.addButton(self.run_by_rounds)

        # ---- 行 7：脚本持续运行 ------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_14 = QtWidgets.QLabel()
        self.label_14.setObjectName("label_14")
        row.addWidget(self.label_14)

        self.loop_min = QtWidgets.QDoubleSpinBox()
        self.loop_min.setObjectName("loop_min")
        self.loop_min.setMinimumSize(QtCore.QSize(90, 30))
        self.loop_min.setMinimum(1.0)
        self.loop_min.setMaximum(300.0)
        self.loop_min.setSingleStep(1.0)
        self.loop_min.setProperty("value", 90.0)
        row.addWidget(self.loop_min)

        self.label_16 = QtWidgets.QLabel()
        self.label_16.setObjectName("label_16")
        row.addWidget(self.label_16)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 8：每次匹配间隔 ------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_17 = QtWidgets.QLabel()
        self.label_17.setObjectName("label_17")
        row.addWidget(self.label_17)

        self.interval_seconds = QtWidgets.QDoubleSpinBox()
        self.interval_seconds.setObjectName("interval_seconds")
        self.interval_seconds.setMinimumSize(QtCore.QSize(80, 30))
        self.interval_seconds.setMinimum(0.1)
        self.interval_seconds.setMaximum(60.0)
        self.interval_seconds.setSingleStep(0.1)
        self.interval_seconds.setProperty("value", 5.0)
        row.addWidget(self.interval_seconds)

        self.label_20 = QtWidgets.QLabel()
        self.label_20.setObjectName("label_20")
        row.addWidget(self.label_20)

        self.interval_seconds_max = QtWidgets.QDoubleSpinBox()
        self.interval_seconds_max.setObjectName("interval_seconds_max")
        self.interval_seconds_max.setMinimumSize(QtCore.QSize(80, 30))
        self.interval_seconds_max.setMinimum(1.0)
        self.interval_seconds_max.setMaximum(120.0)
        self.interval_seconds_max.setSingleStep(0.1)
        self.interval_seconds_max.setProperty("value", 8.0)
        row.addWidget(self.interval_seconds_max)

        self.label_15 = QtWidgets.QLabel()
        self.label_15.setObjectName("label_15")
        row.addWidget(self.label_15)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 9：点击坐标偏移 ------------------------------------ #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_18 = QtWidgets.QLabel()
        self.label_18.setObjectName("label_18")
        row.addWidget(self.label_18)

        self.click_deviation = QtWidgets.QSpinBox()
        self.click_deviation.setObjectName("click_deviation")
        self.click_deviation.setMinimumSize(QtCore.QSize(80, 30))
        self.click_deviation.setMinimum(20)
        self.click_deviation.setMaximum(100)
        self.click_deviation.setProperty("value", 35)
        self.click_deviation.setDisplayIntegerBase(10)
        row.addWidget(self.click_deviation)

        self.label_19 = QtWidgets.QLabel()
        self.label_19.setObjectName("label_19")
        row.addWidget(self.label_19)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 单选互斥：匹配目标 ------------------------------------- #
        self.buttonGroup = QtWidgets.QButtonGroup(self.groupBox_2)
        self.buttonGroup.setObjectName("connection_mode_button_group")
        self.buttonGroup.addButton(self.rd_btn_windows_mod)
        self.buttonGroup.addButton(self.rd_btn_android_adb)

        layout.addStretch(1)

    # ================================================================== #
    #  高级设置：groupBox
    # ================================================================== #
    def _build_advanced_group(self):
        self.groupBox = QtWidgets.QGroupBox()
        self.groupBox.setObjectName("groupBox")

        layout = QtWidgets.QVBoxLayout(self.groupBox)
        layout.setContentsMargins(14, 20, 14, 14)
        layout.setSpacing(10)

        # ---- 行 1：屏幕缩放 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_23 = QtWidgets.QLabel()
        self.label_23.setObjectName("label_23")
        row.addWidget(self.label_23)

        self.screen_rate = QtWidgets.QDoubleSpinBox()
        self.screen_rate.setObjectName("screen_rate")
        self.screen_rate.setMinimumSize(QtCore.QSize(80, 30))
        self.screen_rate.setMinimum(1.0)
        self.screen_rate.setMaximum(10.0)
        self.screen_rate.setSingleStep(0.05)
        self.screen_rate.setProperty("value", 1.25)
        row.addWidget(self.screen_rate)

        self.label_24 = QtWidgets.QLabel()
        self.label_24.setObjectName("label_24")
        row.addWidget(self.label_24)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 2：运行模式 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_7 = QtWidgets.QLabel()
        self.label_7.setObjectName("label_7")
        row.addWidget(self.label_7)

        self.runmod_nomal = QtWidgets.QRadioButton()
        self.runmod_nomal.setObjectName("runmod_nomal")
        self.runmod_nomal.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.runmod_nomal.setChecked(True)
        row.addWidget(self.runmod_nomal)

        self.runmod_compatibility = QtWidgets.QRadioButton()
        self.runmod_compatibility.setObjectName("runmod_compatibility")
        self.runmod_compatibility.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.runmod_compatibility)
        row.addStretch(1)
        layout.addLayout(row)

        # ---- 行 3：压缩截图 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_8 = QtWidgets.QLabel()
        self.label_8.setObjectName("label_8")
        row.addWidget(self.label_8)

        self.image_compression = QtWidgets.QSlider()
        self.image_compression.setObjectName("image_compression")
        self.image_compression.setMinimum(40)
        self.image_compression.setMaximum(100)
        self.image_compression.setProperty("value", 80)
        self.image_compression.setSliderPosition(80)
        self.image_compression.setOrientation(QtCore.Qt.Horizontal)
        self.image_compression.setInvertedAppearance(False)
        self.image_compression.setInvertedControls(False)
        self.image_compression.setTickPosition(QtWidgets.QSlider.TicksBelow)
        self.image_compression.setTickInterval(10)
        self.image_compression.setMinimumHeight(38)

        compression_layout = QtWidgets.QVBoxLayout()
        compression_layout.setContentsMargins(0, 0, 0, 0)
        compression_layout.setSpacing(0)
        compression_layout.addWidget(self.image_compression)

        self.image_compression_scale = QtWidgets.QWidget()
        self.image_compression_scale.setObjectName("image_compression_scale")
        scale_layout = QtWidgets.QGridLayout(self.image_compression_scale)
        scale_layout.setContentsMargins(0, 0, 0, 0)
        scale_layout.setSpacing(0)
        for index, value in enumerate(range(40, 101, 10)):
            scale_label = QtWidgets.QLabel("%d%%" % value)
            scale_label.setAlignment(QtCore.Qt.AlignCenter)
            scale_label.setObjectName("image_compression_tick_%d" % value)
            scale_layout.addWidget(scale_label, 0, index)
            scale_layout.setColumnStretch(index, 1)
        compression_layout.addWidget(self.image_compression_scale)
        row.addLayout(compression_layout, 1)
        layout.addLayout(row)

        # ---- 行 4：匹配方法 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_9 = QtWidgets.QLabel()
        self.label_9.setObjectName("label_9")
        row.addWidget(self.label_9)

        self.template_matching = QtWidgets.QRadioButton()
        self.template_matching.setObjectName("template_matching")
        self.template_matching.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.template_matching.setChecked(True)
        row.addWidget(self.template_matching)

        self.sift_matching = QtWidgets.QRadioButton()
        self.sift_matching.setObjectName("sift_matching")
        self.sift_matching.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.sift_matching)
        row.addStretch(1)
        layout.addLayout(row)

        # 单选分组：运行模式与匹配方法是两个独立维度，必须各自加入 QButtonGroup。
        # 否则 Qt 会把同一父控件下所有未分组的 QRadioButton 视为一组，
        # 出现“选了运行模式就取消匹配方法”的互斥问题。
        self.run_mode_button_group = QtWidgets.QButtonGroup(self.groupBox)
        self.run_mode_button_group.setObjectName("run_mode_button_group")
        self.run_mode_button_group.setExclusive(True)
        self.run_mode_button_group.addButton(self.runmod_nomal)
        self.run_mode_button_group.addButton(self.runmod_compatibility)

        self.match_method_button_group = QtWidgets.QButtonGroup(self.groupBox)
        self.match_method_button_group.setObjectName("match_method_button_group")
        self.match_method_button_group.setExclusive(True)
        self.match_method_button_group.addButton(self.template_matching)
        self.match_method_button_group.addButton(self.sift_matching)

        # ---- 行 5：完成后动作 --------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_10 = QtWidgets.QLabel()
        self.label_10.setObjectName("label_10")
        row.addWidget(self.label_10)

        self.if_end_do = QtWidgets.QComboBox()
        self.if_end_do.setObjectName("if_end_do")
        self.if_end_do.setEditable(True)
        for _ in range(4):
            self.if_end_do.addItem("")
        row.addWidget(self.if_end_do, 1)
        layout.addLayout(row)

        # ---- 行 6：其他设置 ----------------------------------------- #
        row = QtWidgets.QHBoxLayout()
        row.setSpacing(10)
        self.label_11 = QtWidgets.QLabel()
        self.label_11.setObjectName("label_11")
        row.addWidget(self.label_11)

        self.debug = QtWidgets.QCheckBox()
        self.debug.setObjectName("debug")
        self.debug.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.debug)

        self.set_priority = QtWidgets.QCheckBox()
        self.set_priority.setObjectName("set_priority")
        self.set_priority.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.set_priority)

        self.config_set_btn = QtWidgets.QPushButton()
        self.config_set_btn.setObjectName("config_set_btn")
        self.config_set_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        row.addWidget(self.config_set_btn)
        row.addStretch(1)
        layout.addLayout(row)

        layout.addStretch(1)

    # ================================================================== #
    #  左侧面板
    # ================================================================== #
    def _build_flow_body_page(self):
        self.flow_body_editor = FlowBodyEditor()

    def _build_theme_settings_page(self):
        self.theme_settings_page = QtWidgets.QWidget()
        self.theme_settings_page.setObjectName("theme_settings_page")
        layout = QtWidgets.QVBoxLayout(self.theme_settings_page)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(14)

        self.theme_preset_combo = QtWidgets.QComboBox()
        self.theme_preset_combo.setObjectName("theme_preset_combo")
        theme_form = QtWidgets.QFormLayout()
        theme_form.addRow("配色：", self.theme_preset_combo)

        image_row = QtWidgets.QHBoxLayout()
        self.theme_background_path = QtWidgets.QLineEdit()
        self.theme_background_path.setObjectName("theme_background_path")
        self.theme_background_path.setReadOnly(True)
        self.theme_background_path.setPlaceholderText("未设置")
        image_row.addWidget(self.theme_background_path, 1)

        self.theme_choose_image_btn = QtWidgets.QPushButton("选择图片")
        self.theme_choose_image_btn.setObjectName("theme_choose_image_btn")
        self.theme_clear_image_btn = QtWidgets.QPushButton("清除")
        self.theme_clear_image_btn.setObjectName("theme_clear_image_btn")
        image_row.addWidget(self.theme_choose_image_btn)
        image_row.addWidget(self.theme_clear_image_btn)
        theme_form.addRow("背景图：", image_row)

        opacity_row = QtWidgets.QHBoxLayout()
        self.theme_opacity_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.theme_opacity_slider.setObjectName("theme_opacity_slider")
        self.theme_opacity_slider.setRange(0, 100)
        self.theme_opacity_slider.setSingleStep(1)
        self.theme_opacity_slider.setPageStep(10)
        self.theme_opacity_slider.setTickPosition(QtWidgets.QSlider.TicksBelow)
        self.theme_opacity_slider.setTickInterval(10)
        opacity_row.addWidget(self.theme_opacity_slider, 1)
        self.theme_opacity_label = QtWidgets.QLabel("35%")
        self.theme_opacity_label.setObjectName("theme_opacity_label")
        self.theme_opacity_label.setMinimumWidth(44)
        self.theme_opacity_label.setAlignment(
            QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter
        )
        opacity_row.addWidget(self.theme_opacity_label)
        theme_form.addRow("图片透明度：", opacity_row)

        # ---- 背景显示模式 / 模糊 / 暗化 ------------------------------ #
        self.theme_bg_mode_combo = QtWidgets.QComboBox()
        self.theme_bg_mode_combo.setObjectName("theme_bg_mode_combo")
        for mode_key in _BG_MODES:
            self.theme_bg_mode_combo.addItem(_BG_MODE_LABELS[mode_key], mode_key)
        theme_form.addRow("显示模式：", self.theme_bg_mode_combo)

        blur_row = QtWidgets.QHBoxLayout()
        self.theme_blur_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.theme_blur_slider.setObjectName("theme_blur_slider")
        self.theme_blur_slider.setRange(0, 100)
        self.theme_blur_slider.setSingleStep(1)
        self.theme_blur_slider.setPageStep(10)
        blur_row.addWidget(self.theme_blur_slider, 1)
        self.theme_blur_label = QtWidgets.QLabel("0")
        self.theme_blur_label.setObjectName("theme_blur_label")
        self.theme_blur_label.setMinimumWidth(44)
        self.theme_blur_label.setAlignment(
            QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter
        )
        blur_row.addWidget(self.theme_blur_label)
        theme_form.addRow("背景模糊：", blur_row)

        darken_row = QtWidgets.QHBoxLayout()
        self.theme_darken_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.theme_darken_slider.setObjectName("theme_darken_slider")
        self.theme_darken_slider.setRange(0, 100)
        self.theme_darken_slider.setSingleStep(1)
        self.theme_darken_slider.setPageStep(10)
        darken_row.addWidget(self.theme_darken_slider, 1)
        self.theme_darken_label = QtWidgets.QLabel("0")
        self.theme_darken_label.setObjectName("theme_darken_label")
        self.theme_darken_label.setMinimumWidth(44)
        self.theme_darken_label.setAlignment(
            QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter
        )
        darken_row.addWidget(self.theme_darken_label)
        theme_form.addRow("背景暗化：", darken_row)
        layout.addLayout(theme_form)

        # ---- 强调色 / 字体 / 圆角 ----------------------------------- #
        accent_box = QtWidgets.QGroupBox("强调色与字体")
        accent_box.setObjectName("theme_accent_box")
        accent_form = QtWidgets.QFormLayout(accent_box)
        accent_row = QtWidgets.QHBoxLayout()
        self.theme_accent_preview = QtWidgets.QFrame()
        self.theme_accent_preview.setObjectName("theme_accent_preview")
        self.theme_accent_preview.setFixedSize(26, 26)
        accent_row.addWidget(self.theme_accent_preview)
        self.theme_accent_label = QtWidgets.QLabel("跟随配色")
        self.theme_accent_label.setObjectName("theme_accent_label")
        accent_row.addWidget(self.theme_accent_label, 1)
        self.theme_accent_pick_btn = QtWidgets.QPushButton("自定义强调色…")
        self.theme_accent_pick_btn.setObjectName("theme_accent_pick_btn")
        accent_row.addWidget(self.theme_accent_pick_btn)
        self.theme_accent_reset_btn = QtWidgets.QPushButton("还原")
        self.theme_accent_reset_btn.setObjectName("theme_accent_reset_btn")
        accent_row.addWidget(self.theme_accent_reset_btn)
        accent_form.addRow(accent_row)

        self.theme_font_family_combo = QtWidgets.QComboBox()
        self.theme_font_family_combo.setObjectName("theme_font_family_combo")
        for family_key in _FONT_FAMILY_CHOICES:
            self.theme_font_family_combo.addItem(family_key, family_key)
        accent_form.addRow("界面字体：", self.theme_font_family_combo)

        size_row = QtWidgets.QHBoxLayout()
        self.theme_font_size_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.theme_font_size_slider.setObjectName("theme_font_size_slider")
        self.theme_font_size_slider.setRange(8, 15)
        self.theme_font_size_slider.setSingleStep(1)
        self.theme_font_size_slider.setPageStep(1)
        size_row.addWidget(self.theme_font_size_slider, 1)
        self.theme_font_size_label = QtWidgets.QLabel("10pt")
        self.theme_font_size_label.setObjectName("theme_font_size_label")
        self.theme_font_size_label.setMinimumWidth(44)
        self.theme_font_size_label.setAlignment(
            QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter
        )
        size_row.addWidget(self.theme_font_size_label)
        accent_form.addRow("字体大小：", size_row)

        radius_row = QtWidgets.QHBoxLayout()
        self.theme_radius_slider = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.theme_radius_slider.setObjectName("theme_radius_slider")
        self.theme_radius_slider.setRange(0, 18)
        self.theme_radius_slider.setSingleStep(1)
        self.theme_radius_slider.setPageStep(2)
        radius_row.addWidget(self.theme_radius_slider, 1)
        self.theme_radius_label = QtWidgets.QLabel("6px")
        self.theme_radius_label.setObjectName("theme_radius_label")
        self.theme_radius_label.setMinimumWidth(44)
        self.theme_radius_label.setAlignment(
            QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter
        )
        radius_row.addWidget(self.theme_radius_label)
        accent_form.addRow("控件圆角：", radius_row)
        layout.addWidget(accent_box)

        # ---- 自动切换 / 每日随缘 ------------------------------------ #
        auto_box = QtWidgets.QGroupBox("自动切换")
        auto_box.setObjectName("theme_auto_box")
        auto_form = QtWidgets.QFormLayout(auto_box)
        self.theme_auto_enable = QtWidgets.QCheckBox("按时段自动切换深浅主题")
        self.theme_auto_enable.setObjectName("theme_auto_enable")
        auto_form.addRow(self.theme_auto_enable)
        self.theme_day_combo = QtWidgets.QComboBox()
        self.theme_day_combo.setObjectName("theme_day_combo")
        for key in _LIGHT_THEME_KEYS:
            self.theme_day_combo.addItem(_THEME_LABELS[key], key)
        auto_form.addRow("白天主题：", self.theme_day_combo)
        self.theme_night_combo = QtWidgets.QComboBox()
        self.theme_night_combo.setObjectName("theme_night_combo")
        for key in _DARK_THEME_KEYS:
            self.theme_night_combo.addItem(_THEME_LABELS[key], key)
        auto_form.addRow("夜间主题：", self.theme_night_combo)
        time_row = QtWidgets.QHBoxLayout()
        self.theme_day_time_edit = QtWidgets.QTimeEdit(QtCore.QTime(7, 0))
        self.theme_day_time_edit.setObjectName("theme_day_time_edit")
        self.theme_day_time_edit.setDisplayFormat("HH:mm")
        time_row.addWidget(QtWidgets.QLabel("白天从"))
        time_row.addWidget(self.theme_day_time_edit)
        self.theme_night_time_edit = QtWidgets.QTimeEdit(QtCore.QTime(19, 0))
        self.theme_night_time_edit.setObjectName("theme_night_time_edit")
        self.theme_night_time_edit.setDisplayFormat("HH:mm")
        time_row.addWidget(QtWidgets.QLabel("夜间从"))
        time_row.addWidget(self.theme_night_time_edit)
        time_row.addStretch(1)
        auto_form.addRow(time_row)
        self.theme_auto_hint = QtWidgets.QLabel("开启后每 5 分钟检查一次当前时段。")
        self.theme_auto_hint.setObjectName("theme_auto_hint")
        auto_form.addRow(self.theme_auto_hint)
        layout.addWidget(auto_box)

        # ---- 每日随缘 / 导入导出 ------------------------------------ #
        extra_row = QtWidgets.QHBoxLayout()
        self.theme_gacha_btn = QtWidgets.QPushButton("每日随缘抽主题")
        self.theme_gacha_btn.setObjectName("theme_gacha_btn")
        extra_row.addWidget(self.theme_gacha_btn)
        extra_row.addStretch(1)
        self.theme_export_btn = QtWidgets.QPushButton("导出配色…")
        self.theme_export_btn.setObjectName("theme_export_btn")
        extra_row.addWidget(self.theme_export_btn)
        self.theme_import_btn = QtWidgets.QPushButton("导入配色…")
        self.theme_import_btn.setObjectName("theme_import_btn")
        extra_row.addWidget(self.theme_import_btn)
        layout.addLayout(extra_row)

        self.theme_hint_label = QtWidgets.QLabel(
            "背景会显示在设置页和日志区；调整后点击保存。"
        )
        self.theme_hint_label.setObjectName("theme_hint_label")
        self.theme_hint_label.setWordWrap(True)
        layout.addWidget(self.theme_hint_label)

        layout.addStretch(1)
        bottom_row = QtWidgets.QHBoxLayout()
        self.theme_reset_btn = QtWidgets.QPushButton("恢复默认")
        self.theme_reset_btn.setObjectName("theme_reset_btn")
        bottom_row.addWidget(self.theme_reset_btn)
        bottom_row.addStretch(1)
        self.theme_save_btn = QtWidgets.QPushButton("保存主题")
        self.theme_save_btn.setObjectName("theme_save_btn")
        bottom_row.addWidget(self.theme_save_btn)
        layout.addLayout(bottom_row)

        # 预设下拉框 + 缩略图（BASE+ACCENT 双色块）
        self._refresh_theme_preset_combo()

    def _theme_display_name(self, key):
        if key.startswith("custom:"):
            return key[len("custom:"):] + _CUSTOM_THEME_SUFFIX
        return _THEME_LABELS.get(key, key)

    def _make_theme_icon(self, key):
        palette = _resolve_theme_key(key)
        base = _qcolor_safe(palette["BASE"])
        accent = _qcolor_safe(palette["ACCENT"])
        icon = QtGui.QPixmap(32, 20)
        icon.fill(QtCore.Qt.transparent)
        painter = QtGui.QPainter(icon)
        painter.setRenderHint(QtGui.QPainter.Antialiasing, True)
        painter.setPen(QtCore.Qt.NoPen)
        painter.setBrush(base)
        painter.drawRoundedRect(0, 0, 32, 20, 3, 3)
        painter.setBrush(accent)
        painter.drawRoundedRect(13, 0, 19, 20, 3, 3)
        painter.end()
        return QtGui.QIcon(icon)

    def _refresh_theme_preset_combo(self):
        combo = self.theme_preset_combo
        if combo is None:
            return
        current = combo.currentData() or self._theme_name
        combo.blockSignals(True)
        combo.clear()
        for key in _THEME_PALETTES:
            combo.addItem(self._theme_display_name(key), key)
            combo.setItemIcon(combo.count() - 1, self._make_theme_icon(key))
        for key in sorted(_load_custom_themes().keys()):
            combo.addItem(self._theme_display_name(key), key)
            combo.setItemIcon(combo.count() - 1, self._make_theme_icon(key))
        index = combo.findData(current)
        combo.setCurrentIndex(index if index >= 0 else 0)
        combo.blockSignals(False)

    def _build_left_panel(self):
        self.leftPanel = QtWidgets.QWidget()
        self.leftPanel.setObjectName("leftPanel")
        self.leftPanel.setMinimumWidth(500)
        self.leftPanel.setMaximumWidth(600)

        layout = QtWidgets.QVBoxLayout(self.leftPanel)
        layout.setContentsMargins(0, 0, 0, 0)
        self.settings_tabs = QtWidgets.QTabWidget(self.leftPanel)
        self.settings_tabs.setObjectName("settings_tabs")

        for page_name, content_widget in (
            ("base_settings_page", self.groupBox_2),
            ("flow_body_settings_page", self.flow_body_editor),
            ("advanced_settings_page", self.groupBox),
            ("theme_settings_page", self.theme_settings_page),
        ):
            page = _ThemeBackgroundWidget()
            page.setObjectName(page_name)
            self._register_background_widget(page)
            page_layout = QtWidgets.QVBoxLayout(page)
            page_layout.setContentsMargins(0, 8, 0, 0)
            scroll = QtWidgets.QScrollArea()
            scroll.setObjectName(page_name + "_scroll")
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
            scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
            scroll.setStyleSheet(
                "QScrollArea { border: none; background: transparent; }"
                "QScrollArea::viewport { background: transparent; }"
            )
            scroll.viewport().setAttribute(
                QtCore.Qt.WA_TranslucentBackground, True
            )
            scroll.setWidget(content_widget)
            scroll.setAutoFillBackground(False)
            scroll.viewport().setAutoFillBackground(False)
            content_widget.setAutoFillBackground(False)
            content_widget.setAttribute(
                QtCore.Qt.WA_TranslucentBackground, True
            )
            content_widget.setAttribute(
                QtCore.Qt.WA_NoSystemBackground, True
            )
            page_layout.addWidget(scroll)
            self.settings_tabs.addTab(page, "")

        layout.addWidget(self.settings_tabs)

    def _register_background_widget(self, widget):
        self._theme_background_widgets.append(widget)
        # 追加注册的控件立即同步当前背景设置，避免漏刷
        widget.set_theme_background(
            self._background_image,
            self._background_opacity,
            self._background_mode,
            self._background_blur,
            self._background_darken,
        )

    # ================================================================== #
    #  右侧面板：进度 + 日志
    # ================================================================== #
    def _build_right_panel(self):
        self.rightPanel = _ThemeBackgroundWidget()
        self.rightPanel.setObjectName("rightPanel")
        self._register_background_widget(self.rightPanel)

        layout = QtWidgets.QVBoxLayout(self.rightPanel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # ---- 进度区 ------------------------------------------------ #
        progress_box = QtWidgets.QGroupBox()
        progress_box.setObjectName("progress_box")
        progress_box.setTitle("")                                  # 占位，避免默认标题
        p_layout = QtWidgets.QVBoxLayout(progress_box)
        p_layout.setContentsMargins(12, 16, 12, 12)
        p_layout.setSpacing(8)

        self.label_12 = QtWidgets.QLabel()
        self.label_12.setObjectName("label_12")
        p_layout.addWidget(self.label_12)

        self.loop_progress = QtWidgets.QProgressBar()
        self.loop_progress.setObjectName("loop_progress")
        self.loop_progress.setProperty("value", 24)
        self.loop_progress.setMinimumHeight(28)
        p_layout.addWidget(self.loop_progress)

        layout.addWidget(progress_box)

        # ---- 日志区 ------------------------------------------------ #
        log_box = QtWidgets.QGroupBox()
        log_box.setObjectName("log_box")
        log_box.setTitle("")                                       # 占位
        l_layout = QtWidgets.QVBoxLayout(log_box)
        l_layout.setContentsMargins(12, 16, 12, 12)
        l_layout.setSpacing(8)

        log_header = QtWidgets.QHBoxLayout()
        log_header.setContentsMargins(0, 0, 0, 0)
        log_header.setSpacing(8)

        self.label_13 = QtWidgets.QLabel()
        self.label_13.setObjectName("label_13")
        log_header.addWidget(self.label_13)
        log_header.addStretch(1)

        self.log_follow = QtWidgets.QCheckBox()
        self.log_follow.setObjectName("log_follow")
        self.log_follow.setChecked(True)
        self.log_follow.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        log_header.addWidget(self.log_follow)

        self.log_copy_btn = QtWidgets.QPushButton()
        self.log_copy_btn.setObjectName("log_copy_btn")
        self.log_copy_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.log_copy_btn.setMinimumHeight(26)
        log_header.addWidget(self.log_copy_btn)

        self.log_clear_btn = QtWidgets.QPushButton()
        self.log_clear_btn.setObjectName("log_clear_btn")
        self.log_clear_btn.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        self.log_clear_btn.setMinimumHeight(26)
        log_header.addWidget(self.log_clear_btn)
        l_layout.addLayout(log_header)

        self.run_log = QtWidgets.QTextBrowser()
        self.run_log.setObjectName("run_log")
        self.run_log.viewport().setProperty(
            "cursor", QtGui.QCursor(QtCore.Qt.IBeamCursor))
        self.run_log.setReadOnly(True)
        self.run_log.setOpenExternalLinks(True)
        self.run_log.setLineWrapMode(QtWidgets.QTextEdit.WidgetWidth)
        self.run_log.document().setMaximumBlockCount(3000)
        self.run_log.setAttribute(QtCore.Qt.WA_TranslucentBackground, True)
        self.run_log.setAutoFillBackground(False)
        self.run_log.viewport().setAttribute(
            QtCore.Qt.WA_TranslucentBackground, True
        )
        self.run_log.viewport().setAttribute(
            QtCore.Qt.WA_NoSystemBackground, True
        )
        self.run_log.viewport().setAutoFillBackground(False)
        self.run_log.viewport().setStyleSheet("background: transparent;")
        l_layout.addWidget(self.run_log, 1)

        layout.addWidget(log_box, 1)

    # ================================================================== #
    #  底部按钮条
    # ================================================================== #
    def _build_bottom_bar(self):
        self.bottomBar = QtWidgets.QWidget()
        self.bottomBar.setObjectName("bottomBar")

        layout = QtWidgets.QHBoxLayout(self.bottomBar)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.btn_exit = QtWidgets.QPushButton()
        self.btn_exit.setObjectName("btn_exit")
        self.btn_exit.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        layout.addWidget(self.btn_exit)

        layout.addStretch(1)

        self.btn_start = QtWidgets.QPushButton()
        self.btn_start.setObjectName("btn_start")
        self.btn_start.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        layout.addWidget(self.btn_start)

        self.btn_pause = QtWidgets.QPushButton()
        self.btn_pause.setObjectName("btn_pause")
        self.btn_pause.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        layout.addWidget(self.btn_pause)

        self.btn_resume = QtWidgets.QPushButton()
        self.btn_resume.setObjectName("btn_resume")
        self.btn_resume.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        layout.addWidget(self.btn_resume)

        self.btn_stop = QtWidgets.QPushButton()
        self.btn_stop.setObjectName("btn_stop")
        self.btn_stop.setCursor(QtGui.QCursor(QtCore.Qt.PointingHandCursor))
        layout.addWidget(self.btn_stop)

    # ================================================================== #
    #  组装
    # ================================================================== #
    def _assemble(self, MainWindow):
        root = QtWidgets.QVBoxLayout(self.centralwidget)
        root.setContentsMargins(14, 14, 14, 14)
        root.setSpacing(10)

        # 主区：左 | 竖线 | 右
        main = QtWidgets.QHBoxLayout()
        main.setSpacing(10)
        main.addWidget(self.leftPanel, 0)

        self.line = QtWidgets.QFrame()
        self.line.setObjectName("line")
        self.line.setFrameShape(QtWidgets.QFrame.VLine)
        self.line.setFrameShadow(QtWidgets.QFrame.Sunken)
        main.addWidget(self.line)

        main.addWidget(self.rightPanel, 1)
        root.addLayout(main, 1)

        # 横分割线
        self.line_2 = QtWidgets.QFrame()
        self.line_2.setObjectName("line_2")
        self.line_2.setFrameShape(QtWidgets.QFrame.HLine)
        self.line_2.setFrameShadow(QtWidgets.QFrame.Sunken)
        root.addWidget(self.line_2)

        root.addWidget(self.bottomBar)

    # ================================================================== #
    #  样式：统一放大控件尺寸与字体
    # ================================================================== #
    def _apply_style(self):
        self._stylesheet_template = """
            QWidget {
                font-family: @FONT_FAMILY@;
                font-size: @FONT_SIZE@;
                color: @TEXT@;
            }
            QWidget#centralwidget {
                background-color: @BASE@;
            }

            /* ---- 输入类控件 ---- */
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                color: @TEXT@;
                background-color: @INPUT@;
                border: 1px solid @BORDER@;
                border-radius: @RADIUS_INPUT@;
                min-height: 26px;
                padding: 2px 5px;
            }
            QLineEdit:focus, QComboBox:focus,
            QSpinBox:focus, QDoubleSpinBox:focus {
                border: 1px solid @FOCUS@;
            }

            /* ---- 按钮 ---- */
            QPushButton {
                color: @TEXT@;
                background-color: @INPUT@;
                border: 1px solid @BORDER@;
                border-radius: @RADIUS_BTN@;
                min-height: 28px;
                min-width: 72px;
                padding: 3px 8px;
            }
            QPushButton:hover {
                background-color: @SURFACE_ALT@;
                border-color: @FOCUS@;
            }
            QPushButton:pressed {
                background-color: @ACCENT_PRESSED@;
            }
            QPushButton:disabled {
                color: @MUTED@;
                background-color: @SURFACE_ALT@;
                border-color: @BORDER@;
            }
            QPushButton#btn_start, QPushButton#btn_multi_open {
                color: @ACCENT_TEXT@;
                background-color: @ACCENT@;
                border-color: @ACCENT@;
                font-weight: bold;
            }
            QPushButton#btn_start:hover, QPushButton#btn_multi_open:hover {
                background-color: @ACCENT_HOVER@;
                border-color: @ACCENT_HOVER@;
            }
            QPushButton#btn_stop {
                color: @DANGER_TEXT@;
                background-color: @DANGER_BG@;
                border-color: @DANGER_BORDER@;
            }

            /* ---- 单选框 / 复选框 ---- */
            QRadioButton, QCheckBox {
                min-height: 22px;
                spacing: 5px;
            }
            QRadioButton::indicator, QCheckBox::indicator {
                width: 14px;
                height: 14px;
            }

            /* ---- 标签 ---- */
            QLabel {
                font-size: @FONT_SIZE@;
                min-height: 20px;
                background: transparent;
            }

            QTabWidget::pane {
                background-color: @SURFACE@;
                border: 1px solid @BORDER@;
                border-radius: @RADIUS_TAB@;
                top: -1px;
            }
            QTabBar::tab {
                color: @MUTED@;
                background-color: @HEADER@;
                border: 1px solid @BORDER@;
                border-top-left-radius: @RADIUS_INPUT@;
                border-top-right-radius: @RADIUS_INPUT@;
                min-height: 26px;
                padding: 4px 11px;
                margin-right: 3px;
            }
            QTabBar::tab:selected {
                color: @ACCENT@;
                background-color: @SURFACE@;
                border-bottom-color: @SURFACE@;
            }
            QTabBar::tab:hover:!selected {
                background-color: @SURFACE_ALT@;
            }

            /* ---- 分组框 ---- */
            QGroupBox {
                color: @TEXT@;
                background-color: @SURFACE@;
                border: 1px solid @BORDER@;
                border-radius: @RADIUS_GROUP@;
                font-weight: bold;
                margin-top: 10px;
                padding: 8px 8px 6px 8px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
                background-color: @SURFACE@;
            }
            QGroupBox#log_box {
                background-color: @SURFACE@;
            }

            /* ---- 表格与日志 ---- */
            QTableWidget, QListWidget, QTextBrowser {
                color: @TEXT@;
                background-color: @SURFACE@;
                alternate-background-color: @SURFACE_ALT@;
                border: 1px solid @BORDER@;
                border-radius: @RADIUS_LOG@;
                selection-background-color: @SELECT@;
                selection-color: @SELECT_TEXT@;
            }
            QTextBrowser {
                background-color: transparent;
            }
            QHeaderView::section {
                color: @TEXT@;
                background-color: @HEADER@;
                border: none;
                border-bottom: 1px solid @BORDER@;
                padding: 6px 8px;
                font-weight: bold;
            }
            QTableWidget::item {
                padding: 4px;
                border-bottom: 1px solid @BORDER@;
            }
            QToolTip {
                color: @ACCENT_TEXT@;
                background-color: @TOOLTIP@;
                border: 1px solid @TOOLTIP@;
                border-radius: @RADIUS_INPUT@;
                padding: 4px 7px;
            }

            /* ---- 滑块 ---- */
            QSlider::groove:horizontal {
                height: 8px;
                background: @BORDER@;
                border-radius: @RADIUS_INPUT@;
            }
            QSlider::handle:horizontal {
                width: 18px;
                height: 18px;
                margin: -6px 0;
                border-radius: @RADIUS_SLIDER@;
                background: @ACCENT@;
            }

            /* ---- 进度条 ---- */
            QProgressBar {
                color: @TEXT@;
                background-color: @HEADER@;
                border: 1px solid @BORDER@;
                border-radius: @RADIUS_BTN@;
                min-height: 28px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: @ACCENT@;
                border-radius: @RADIUS_INPUT@;
            }

            QScrollBar:vertical {
                width: 10px;
                background: transparent;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                min-height: 24px;
                background: @BORDER@;
                border-radius: 5px;
            }
            QScrollBar:horizontal {
                height: 10px;
                background: transparent;
                margin: 2px;
            }
            QScrollBar::handle:horizontal {
                min-width: 24px;
                background: @BORDER@;
                border-radius: 5px;
            }
            QScrollBar::add-line, QScrollBar::sub-line {
                width: 0;
                height: 0;
            }

            /* ---- 日志区 ---- */
            QTextBrowser {
                font-size: @FONT_SIZE@;
                line-height: 145%;
                selection-background-color: @ACCENT@;
                selection-color: @ACCENT_TEXT@;
            }
            QCheckBox#log_follow {
                font-size: @FONT_SIZE@;
                color: @MUTED@;
            }
            QPushButton#log_copy_btn,
            QPushButton#log_clear_btn {
                min-width: 58px;
                min-height: 26px;
                padding: 3px 10px;
            }
        """
        self.apply_theme(
            self._theme_name,
            self._background_image,
            self._background_opacity,
        )

    @staticmethod
    def _has_background(background_image):
        return bool(str(background_image or "").strip())

    @staticmethod
    def _soften_surface_color(color_value, background_opacity):
        """有背景图时降低面板底色不透明度，让背景能透出来。

        颜色形如 #RRGGBB 或 rgba(r,g,b,a)，a 为 0-255。
        """
        color_value = str(color_value).strip()
        match = re.match(r"rgba\((\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)", color_value)
        if match:
            r, g, b, alpha = (
                int(part) for part in match.groups()
            )
        else:
            hex_match = re.match(r"#([0-9a-fA-F]{6})$", color_value)
            if not hex_match:
                return color_value
            value = hex_match.group(1)
            r, g, b = (
                int(value[i : i + 2], 16) for i in (0, 2, 4)
            )
            alpha = 255
        opacity = max(0, min(100, int(background_opacity)))
        # 背景越不透明，面板越透明；再压一层保证不完全遮死
        alpha = int(alpha * (1.0 - opacity / 100.0) * 0.45)
        alpha = max(10, alpha)
        return "rgba(%d,%d,%d,%d)" % (r, g, b, alpha)

    def _theme_signature(
        self,
        theme_name,
        has_background,
        accent_override,
        font_family,
        font_size,
        radius,
        background_mode,
        background_blur,
        background_darken,
    ):
        return (
            theme_name,
            has_background,
            str(accent_override or ""),
            font_family,
            font_size,
            radius,
            background_mode,
            background_blur,
            background_darken,
        )

    def apply_theme(
        self,
        theme_name,
        background_image="",
        background_opacity=35,
        accent_override="",
        font_family="Microsoft YaHei",
        font_size=10,
        radius=6,
        background_mode="crop",
        background_blur=0,
        background_darken=0,
    ):
        theme_name = str(theme_name or "light")
        if theme_name not in _THEME_PALETTES and not theme_name.startswith("custom:"):
            theme_name = "light"
        palette = dict(_resolve_theme_key(theme_name))
        has_background = self._has_background(background_image)
        accent_override = str(accent_override or "").strip()
        font_family = _pick_font_family(font_family)
        font_size = _pick_font_size(font_size)
        radius = _pick_radius(radius)
        background_mode = _pick_mode(background_mode)
        background_blur = max(0, min(100, int(background_blur or 0)))
        background_darken = max(0, min(100, int(background_darken or 0)))

        if accent_override:
            accent = _qcolor_safe(accent_override)
            hover = _lightness_shifted(accent, -0.12)
            pressed = _lightness_shifted(accent, 0.42)
            palette["ACCENT"] = accent.name()
            palette["ACCENT_HOVER"] = hover.name()
            palette["ACCENT_PRESSED"] = pressed.name()
            palette["FOCUS"] = _lightness_shifted(accent, 0.15).name()

        if has_background:
            for surface_key in ("SURFACE", "SURFACE_ALT", "HEADER", "SELECT"):
                palette[surface_key] = self._soften_surface_color(
                    palette[surface_key], background_opacity
                )

        for background_widget in self._theme_background_widgets:
            background_widget.set_theme_background(
                background_image,
                background_opacity,
                background_mode,
                background_blur,
                background_darken,
            )

        signature = self._theme_signature(
            theme_name,
            has_background,
            accent_override,
            font_family,
            font_size,
            radius,
            background_mode,
            background_blur,
            background_darken,
        )
        if signature != self._applied_theme_signature:
            stylesheet = self._stylesheet_template
            replacements = dict(palette)
            replacements["FONT_FAMILY"] = "'" + font_family + "'"
            replacements["FONT_SIZE"] = "%dpt" % font_size
            replacements["RADIUS_INPUT"] = "%dpx" % max(1, radius // 2)
            replacements["RADIUS_BTN"] = "%dpx" % radius
            replacements["RADIUS_GROUP"] = "%dpx" % max(1, radius + 2)
            replacements["RADIUS_TAB"] = "%dpx" % max(1, radius + 1)
            replacements["RADIUS_SLIDER"] = "%dpx" % max(3, radius + 3)
            replacements["RADIUS_LOG"] = "%dpx" % max(1, radius + 2)
            for key, value in replacements.items():
                stylesheet = stylesheet.replace("@%s@" % key, value)
            self.centralwidget.setStyleSheet(stylesheet)
            self._applied_theme_name = theme_name
            self._applied_with_background = has_background
            self._applied_theme_signature = signature
        self.run_log.viewport().setStyleSheet("background: transparent;")
        self._theme_name = theme_name
        self._background_image = background_image or ""
        self._background_opacity = max(
            0, min(100, int(background_opacity))
        )
        self._background_mode = background_mode
        self._background_blur = background_blur
        self._background_darken = background_darken
        self._accent_override = accent_override
        self._font_family = font_family
        self._font_size = font_size
        self._radius = radius

    # ================================================================== #
    #  信号槽连接
    # ================================================================== #
    def _connect_signals(self):
        # 匹配目标：Windows / Android
        self.rd_btn_android_adb.clicked['bool'].connect(self.show_handle_title.setDisabled)
        self.rd_btn_windows_mod.clicked['bool'].connect(self.show_handle_title.setEnabled)
        self.rd_btn_windows_mod.clicked['bool'].connect(self.btn_select_handle.setEnabled)
        self.rd_btn_android_adb.clicked['bool'].connect(self.btn_select_handle.setDisabled)

        # 单开 / 多开
        self.process_num_more.clicked['bool'].connect(self.show_handle_num.show)
        self.process_num_more.clicked['bool'].connect(self.show_handle_title.hide)
        self.process_num_one.clicked['bool'].connect(self.show_handle_num.hide)
        self.process_num_one.clicked['bool'].connect(self.show_handle_title.show)

        # Android 模式禁用多开/单开选择及数量框
        self.rd_btn_android_adb.clicked['bool'].connect(self.process_num_more.setDisabled)
        self.rd_btn_android_adb.clicked['bool'].connect(self.process_num_one.setDisabled)
        self.rd_btn_windows_mod.clicked['bool'].connect(self.process_num_more.setEnabled)
        self.rd_btn_windows_mod.clicked['bool'].connect(self.process_num_one.setEnabled)
        self.rd_btn_android_adb.clicked['bool'].connect(self.show_handle_num.setDisabled)

    # ================================================================== #
    #  初始状态
    # ================================================================== #
    def _apply_initial_state(self):
        self.show_handle_title.show()
        self.show_handle_num.hide()
        self.btn_select_handle.setEnabled(True)

    # ================================================================== #
    #  文字设置
    # ================================================================== #
    def retranslateUi(self, MainWindow):
        _translate = QtCore.QCoreApplication.translate

        # ---- 窗口标题 ----
        MainWindow.setWindowTitle(_translate("MainWindow", "MainWindow"))

        # ---- 高级设置分组 ----
        self.groupBox.setTitle(_translate("MainWindow", "高级设置"))
        self.label_10.setText(_translate("MainWindow", "完成后："))
        self.if_end_do.setCurrentText(_translate("MainWindow", "不执行任何操作"))
        self.if_end_do.setPlaceholderText(_translate("MainWindow", "请选择功能"))
        self.if_end_do.setItemText(0, _translate("MainWindow", "不执行任何操作"))
        self.if_end_do.setItemText(1, _translate("MainWindow", "电脑关机"))
        self.if_end_do.setItemText(2, _translate("MainWindow", "关闭匹配目标窗体"))
        self.if_end_do.setItemText(3, _translate("MainWindow", "关闭脚本"))
        self.label_9.setText(_translate("MainWindow", "匹配方法："))
        self.template_matching.setText(_translate("MainWindow", "模板匹配"))
        self.sift_matching.setText(_translate("MainWindow", "特征点匹配"))
        self.label_8.setText(_translate("MainWindow", "压缩截图："))
        self.label_7.setText(_translate("MainWindow", "运行模式："))
        self.runmod_nomal.setText(_translate("MainWindow", "正常-可后台"))
        self.runmod_compatibility.setText(_translate("MainWindow", "兼容-不可后台"))
        self.label_11.setText(_translate("MainWindow", "其他设置："))
        self.debug.setText(_translate("MainWindow", "开启调试"))
        self.set_priority.setText(_translate("MainWindow", "防闪退"))
        self.config_set_btn.setText(_translate("MainWindow", "配置文件"))
        self.label_23.setText(_translate("MainWindow", "屏幕缩放："))
        self.label_24.setText(_translate("MainWindow", "（设置/屏幕/缩放与布局）"))

        # ---- 基础设置分组 ----
        self.groupBox_2.setTitle(_translate("MainWindow", "基础设置"))
        self.label_multi_open_path.setText(_translate("MainWindow", "程序路径："))
        self.multi_open_path.setPlaceholderText(
            _translate("MainWindow", "选择要运行的 .exe 程序")
        )
        self.btn_select_multi_open_path.setText(_translate("MainWindow", "选择"))
        self.label_multi_open_count.setText(_translate("MainWindow", "数量："))
        self.label_multi_open_interval.setText(_translate("MainWindow", "间隔："))
        self.multi_open_interval.setSuffix(_translate("MainWindow", "秒"))
        self.btn_multi_open.setText(_translate("MainWindow", "运行多开"))
        self.multi_open_use_v5.setText(_translate("MainWindow", "使用 V5 多开器"))
        self.btn_select_v5_path.setText(_translate("MainWindow", "选择 V5"))
        self.rd_btn_windows_mod.setText(_translate("MainWindow", "Windows程序"))
        self.rd_btn_android_adb.setText(_translate("MainWindow", "Android ADB"))
        self.run_by_min.setText(_translate("MainWindow", "按分钟"))
        self.run_by_rounds.setText(_translate("MainWindow", "按轮次"))
        self.label_3.setText(_translate("MainWindow", "目标名称："))
        self.flow_body_enabled.setText(_translate("MainWindow", "启用流程体"))
        self.select_target_path_mode_combobox.setCurrentText(_translate("MainWindow", "御魂"))
        self.select_target_path_mode_combobox.setPlaceholderText(_translate("MainWindow", "请选择功能"))
        for idx, txt in enumerate(["御魂", "探索", "突破", "活动",
                                   "觉醒", "御灵", "百鬼夜行", "自定义"]):
            self.select_target_path_mode_combobox.setItemText(idx, _translate("MainWindow", txt))
        self.show_target_path.setPlaceholderText(_translate("MainWindow", "自定义文件夹路径…"))
        self.select_targetpic_path_btn.setText(_translate("MainWindow", "自定义文件夹"))
        self.custom_mark_image.setItemText(
            0, _translate("MainWindow", "不自定义")
        )
        self.show_handle_num.setText(_translate("MainWindow", "0"))
        self.show_handle_num.setPlaceholderText(
            _translate("MainWindow", "请输入窗体标题或选择窗体"))
        self.show_handle_title.setText(_translate("MainWindow", "阴阳师-网易游戏"))
        self.show_handle_title.setPlaceholderText(
            _translate("MainWindow", "请输入窗体标题或选择窗体"))
        self.btn_select_handle.setText(_translate("MainWindow", "获取窗体"))
        self.image_order_label.setText(_translate("MainWindow", "模板图片管理："))
        self.image_order_btn.setText(_translate("MainWindow", "模板管理"))
        self.targetpic_path_btn.setText(_translate("MainWindow", "img文件夹"))
        self.label_18.setText(_translate("MainWindow", "坐标偏移："))
        self.label_19.setText(_translate("MainWindow", "个像素"))
        self.label_17.setText(_translate("MainWindow", "匹配间隔："))
        self.label_20.setText(_translate("MainWindow", "至"))
        self.label_15.setText(_translate("MainWindow", "秒"))
        self.label_14.setText(_translate("MainWindow", "脚本运行："))
        self.label_16.setText(_translate("MainWindow", "分钟/轮次"))
        self.label.setText(_translate("MainWindow", "匹配目标："))
        self.rd_btn_windows_mod.setText(_translate("MainWindow", "Windows程序"))
        self.rd_btn_android_adb.setText(_translate("MainWindow", "Android ADB"))
        self.label_2.setText(_translate("MainWindow", "选择窗体："))
        self.process_num_one.setText(_translate("MainWindow", "单开"))
        self.process_num_more.setText(_translate("MainWindow", "多开"))
        self.label_21.setText(_translate("MainWindow", "进度计算："))
        self.run_by_min.setText(_translate("MainWindow", "按分钟"))
        self.run_by_rounds.setText(_translate("MainWindow", "按轮次"))
        self.settings_tabs.setTabText(
            0, _translate("MainWindow", "基础设置")
        )
        self.settings_tabs.setTabText(
            1, _translate("MainWindow", "流程体")
        )
        self.settings_tabs.setTabText(
            2, _translate("MainWindow", "高级设置")
        )
        self.settings_tabs.setTabText(
            3, _translate("MainWindow", "主题")
        )

        # ---- 右侧日志与进度 ----
        self.label_13.setText(_translate("MainWindow", "运行日志："))
        self.log_follow.setText(_translate("MainWindow", "自动滚动"))
        self.log_copy_btn.setText(_translate("MainWindow", "复制"))
        self.log_clear_btn.setText(_translate("MainWindow", "清空"))
        self.btn_exit.setText(_translate("MainWindow", "退出"))
        self.btn_resume.setText(_translate("MainWindow", "恢复"))
        self.btn_stop.setText(_translate("MainWindow", "停止"))
        self.btn_pause.setText(_translate("MainWindow", "暂停"))
        self.btn_start.setText(_translate("MainWindow", "开始"))
        self.label_12.setText(_translate("MainWindow", "匹配进度："))