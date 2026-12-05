# -*- coding: utf-8 -*-
import os
import tempfile
import unittest

from PyQt5 import QtCore, QtGui, QtWidgets

from modules.ui import Ui_MainWindow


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
        self.assertEqual(ui.theme_preset_combo.count(), 4)
        self.assertEqual(ui.theme_opacity_slider.minimum(), 0)
        self.assertEqual(ui.theme_opacity_slider.maximum(), 100)
        self.assertFalse(hasattr(ui, "theme_settings_btn"))
        window.close()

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
            transparent_pixel = page_widget.grab().toImage().pixelColor(1, 2)
            log_pixel_position = ui.run_log.mapTo(
                ui.rightPanel, QtCore.QPoint(20, 20)
            )
            transparent_log_pixel = ui.rightPanel.grab().toImage().pixelColor(
                log_pixel_position
            )
            ui.apply_theme("sakura", image_path, 100)
            self.application.processEvents()
            opaque_pixel = page_widget.grab().toImage().pixelColor(1, 2)
            opaque_log_pixel = ui.rightPanel.grab().toImage().pixelColor(
                log_pixel_position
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
                transparent_content_pixel = page.grab().toImage().pixelColor(
                    content_pixel_position
                )
                transparent_area_pixel = page.grab().toImage().pixelColor(
                    image_area_position
                )
                ui.apply_theme("sakura", image_path, 100)
                self.application.processEvents()
                opaque_content_pixel = page.grab().toImage().pixelColor(
                    content_pixel_position
                )
                opaque_area_pixel = page.grab().toImage().pixelColor(
                    image_area_position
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
