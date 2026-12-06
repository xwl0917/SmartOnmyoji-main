# -*- coding: utf-8 -*-
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

from PyQt5 import QtCore, QtGui, QtWidgets

from modules.ui import Ui_MainWindow


def _render_pixel(widget, position, background_widgets, image_path, opacity):
    for background_widget in background_widgets:
        if background_widget is not widget:
            background_widget.set_theme_background("", 0)
    widget.set_theme_background(image_path, opacity)
    image = QtGui.QImage(
        widget.size(), QtGui.QImage.Format_ARGB32_Premultiplied
    )
    image.fill(QtCore.Qt.transparent)
    widget.render(image)
    return image.pixelColor(position)


class ThemeSettingsUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QtWidgets.QApplication.instance()
        if cls.application is None:
            cls.application = QtWidgets.QApplication([])

    def test_theme_controls_are_a_settings_tab(self):
        window = QtWidgets.QMainWindow()
        ui = Ui_MainWindow()
        ui.setupUi(window)

        self.assertEqual(ui.settings_tabs.count(), 4)
        self.assertEqual(ui.settings_tabs.tabText(2), "高级设置")
        self.assertEqual(ui.settings_tabs.tabText(3), "主题")
        self.assertEqual(ui.theme_preset_combo.count(), 8)
        self.assertEqual(ui.theme_opacity_slider.minimum(), 0)
        self.assertEqual(ui.theme_opacity_slider.maximum(), 100)
        self.assertFalse(hasattr(ui, "theme_settings_btn"))
        window.close()

    def test_startup_auto_theme_refreshes_applied_styles(self):
        from smart_onmyoji_start import MainWindow

        probe = Mock()
        probe.theme_auto_enable.isChecked.return_value = True
        probe.theme_day_time_edit.time.return_value = QtCore.QTime(0, 0)
        probe.theme_night_time_edit.time.return_value = QtCore.QTime(23, 59)
        probe.theme_day_combo.currentData.return_value = "dark"
        probe.theme_night_combo.currentData.return_value = "dark"
        probe.theme_preset_combo.currentData.return_value = "light"
        probe.theme_preset_combo.findData.return_value = 1

        MainWindow._apply_auto_theme_for_current_time(probe, startup=True)

        probe.theme_preset_combo.setCurrentIndex.assert_called_once_with(1)
        probe._preview_theme_from_controls.assert_called_once_with()

    def test_roll_daily_theme_uses_random_choice(self):
        from smart_onmyoji_start import MainWindow

        probe = Mock()
        probe.theme_preset_combo.currentData.return_value = "dark"
        probe.theme_preset_combo.findData.return_value = 1
        probe.theme_preset_combo.currentText.return_value = "浅色"

        with patch(
            "smart_onmyoji_start.random.choice", return_value="light"
        ) as choice:
            MainWindow._roll_daily_theme(probe)

        choice.assert_called_once()
        probe.theme_preset_combo.setCurrentIndex.assert_called_once_with(1)
        probe.theme_hint_label.setText.assert_called_once_with(
            "今日随缘抽中「浅色」，点击保存后生效。"
        )

    def test_background_display_mode_recalculates_geometry(self):
        from modules.ui import _ThemeBackgroundWidget

        widget = _ThemeBackgroundWidget()
        widget.resize(100, 100)
        with tempfile.TemporaryDirectory() as folder_path:
            image_path = os.path.join(folder_path, "background.png")
            image = QtGui.QImage(200, 100, QtGui.QImage.Format_RGB32)
            image.fill(QtGui.QColor("#73a9d8"))
            self.assertTrue(image.save(image_path))

            widget.set_theme_background(image_path, 100, "crop")
            self.assertEqual(widget._source_rect, QtCore.QRect(50, 0, 100, 100))

            widget.set_theme_background(image_path, 100, "fit")

        self.assertEqual(widget._target_rect, QtCore.QRect(0, 25, 100, 50))
        self.assertEqual(widget._scaled_background.size(), QtCore.QSize(100, 50))

    def test_background_blur_can_be_applied_during_startup(self):
        from modules.ui import _ThemeBackgroundWidget

        widget = _ThemeBackgroundWidget()
        widget.resize(100, 100)
        with tempfile.TemporaryDirectory() as folder_path:
            image_path = os.path.join(folder_path, "background.png")
            image = QtGui.QImage(200, 100, QtGui.QImage.Format_RGB32)
            image.fill(QtGui.QColor("#73a9d8"))
            self.assertTrue(image.save(image_path))

            widget.set_theme_background(image_path, 35, "crop", 8, 16)

        self.assertEqual(widget._background_blur, 8)
        self.assertFalse(widget._scaled_background.isNull())

    def test_mid_level_background_blur_is_visibly_effective(self):
        from modules.ui import _ThemeBackgroundWidget

        widget = _ThemeBackgroundWidget()
        widget.resize(256, 256)
        with tempfile.TemporaryDirectory() as folder_path:
            image_path = os.path.join(folder_path, "checkerboard.png")
            image = QtGui.QImage(512, 512, QtGui.QImage.Format_RGB32)
            for y in range(512):
                for x in range(512):
                    value = 255 if ((x // 16) + (y // 16)) % 2 else 0
                    image.setPixelColor(x, y, QtGui.QColor(value, value, value))
            self.assertTrue(image.save(image_path))

            widget.set_theme_background(image_path, 100, "stretch", 0)
            sharp = widget._scaled_background.toImage()
            widget.set_theme_background(image_path, 100, "stretch", 13)
            blurred = widget._scaled_background.toImage()

        def standard_deviation(rendered_image):
            values = [
                rendered_image.pixelColor(x, y).red()
                for y in range(0, rendered_image.height(), 2)
                for x in range(0, rendered_image.width(), 2)
            ]
            average = sum(values) / len(values)
            variance = sum((value - average) ** 2 for value in values) / len(values)
            return variance ** 0.5

        self.assertLess(
            standard_deviation(blurred),
            standard_deviation(sharp) * 0.5,
        )

    def test_picking_custom_accent_color_uses_dialog_color(self):
        from smart_onmyoji_start import MainWindow

        probe = Mock()
        probe._accent_override = ""
        probe._resolve_current_palette.return_value = {"ACCENT": "#abcdef"}
        picked_color = QtGui.QColor("#123456")

        with patch(
            "smart_onmyoji_start.QColorDialog.getColor",
            return_value=picked_color,
        ) as get_color:
            MainWindow._pick_accent_color(probe)

        get_color.assert_called_once_with(
            QtGui.QColor("#abcdef"), probe, "选择强调色"
        )
        self.assertEqual(probe._accent_override, "#123456")
        probe.theme_accent_label.setText.assert_called_once_with("#123456")
        probe._update_accent_preview.assert_called_once_with()
        probe._preview_theme_from_controls.assert_called_once_with()

    def test_background_is_applied_to_each_tab_and_log_panel(self):
        window = QtWidgets.QMainWindow()
        ui = Ui_MainWindow()
        ui.setupUi(window)
        window.resize(1100, 700)
        window.show()
        self.application.processEvents()
        with tempfile.TemporaryDirectory() as folder_path:
            image_path = os.path.join(folder_path, "background.png")
            image = QtGui.QImage(32, 24, QtGui.QImage.Format_RGB32)
            image.fill(QtGui.QColor("#73a9d8"))
            self.assertTrue(image.save(image_path))

            ui.apply_theme("sakura", image_path, 62)

            self.assertEqual(ui._theme_name, "sakura")
            self.assertEqual(len(ui._theme_background_widgets), 5)
            for background_widget in ui._theme_background_widgets:
                self.assertEqual(background_widget._background_path, image_path)
                self.assertAlmostEqual(
                    background_widget._background_opacity, 0.62
                )
                self.assertFalse(
                    background_widget._background_pixmap.isNull()
                )

            page_widget = ui.settings_tabs.widget(0)
            ui.apply_theme("sakura", image_path, 0)
            self.application.processEvents()
            transparent_pixel = _render_pixel(
                page_widget,
                QtCore.QPoint(1, 2),
                ui._theme_background_widgets,
                image_path,
                0,
            )
            log_pixel_position = ui.run_log.mapTo(
                ui.rightPanel, QtCore.QPoint(20, 20)
            )
            transparent_log_pixel = _render_pixel(
                ui.rightPanel,
                log_pixel_position,
                ui._theme_background_widgets,
                image_path,
                0,
            )
            ui.apply_theme("sakura", image_path, 100)
            self.application.processEvents()
            opaque_pixel = _render_pixel(
                page_widget,
                QtCore.QPoint(1, 2),
                ui._theme_background_widgets,
                image_path,
                100,
            )
            opaque_log_pixel = _render_pixel(
                ui.rightPanel,
                log_pixel_position,
                ui._theme_background_widgets,
                image_path,
                100,
            )
            self.assertNotEqual(transparent_pixel, opaque_pixel)
            self.assertNotEqual(transparent_log_pixel, opaque_log_pixel)

            for tab_index in (1, 3):
                page = ui.settings_tabs.widget(tab_index)
                scroll = page.findChild(QtWidgets.QScrollArea)
                content = scroll.widget()
                content_pixel_position = content.mapTo(
                    page, QtCore.QPoint(2, 2)
                )
                if tab_index == 1:
                    image_area_position = ui.flow_body_editor.table.mapTo(
                        page, QtCore.QPoint(100, 100)
                    )
                else:
                    image_area_position = QtCore.QPoint(
                        page.width() // 2, page.height() // 2
                    )
                ui.apply_theme("sakura", image_path, 0)
                self.application.processEvents()
                transparent_content_pixel = _render_pixel(
                    page,
                    content_pixel_position,
                    ui._theme_background_widgets,
                    image_path,
                    0,
                )
                transparent_area_pixel = _render_pixel(
                    page,
                    image_area_position,
                    ui._theme_background_widgets,
                    image_path,
                    0,
                )
                ui.apply_theme("sakura", image_path, 100)
                self.application.processEvents()
                opaque_content_pixel = _render_pixel(
                    page,
                    content_pixel_position,
                    ui._theme_background_widgets,
                    image_path,
                    100,
                )
                opaque_area_pixel = _render_pixel(
                    page,
                    image_area_position,
                    ui._theme_background_widgets,
                    image_path,
                    100,
                )
                self.assertNotEqual(
                    transparent_content_pixel,
                    opaque_content_pixel,
                    "background did not reach tab %d content" % tab_index,
                )
                self.assertNotEqual(
                    transparent_area_pixel,
                    opaque_area_pixel,
                    "background did not reach tab %d content area" % tab_index,
                )

            with self.assertRaises(ValueError):
                ui.apply_theme("dark", "missing-background.png", 10)
            self.assertEqual(ui._theme_name, "sakura")
        window.close()


if __name__ == "__main__":
    unittest.main()
