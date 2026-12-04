import os
import tempfile
import unittest

from PyQt5 import QtCore, QtGui, QtWidgets

from modules.ModuleImageOrderDialog import (
    ImageOrderDialog,
    TemplateManagerDialog,
    _TemplatePrecisionDialog,
)


class ImageOrderDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QtWidgets.QApplication.instance()
        if cls.application is None:
            cls.application = QtWidgets.QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.folder_path = self.temp_dir.name
        self._write_image("first.png", QtGui.QColor("red"))
        self._write_image("second.png", QtGui.QColor("blue"))
        self.dialog = ImageOrderDialog(self.folder_path)

    def tearDown(self):
        self.dialog.close()
        self.temp_dir.cleanup()

    def _write_image(self, name, color):
        image = QtGui.QImage(24, 16, QtGui.QImage.Format_RGB32)
        image.fill(color)
        image.save(os.path.join(self.folder_path, name))

    def test_template_thumbnails_display_before_names(self):
        self.assertEqual(self.dialog.list_widget.iconSize(), QtCore.QSize(44, 34))
        for index, name in enumerate(("first.png", "second.png")):
            item = self.dialog.list_widget.item(index)
            self.assertEqual(item.text(), name)
            self.assertFalse(item.icon().isNull())
            icon_size = item.icon().actualSize(self.dialog.list_widget.iconSize())
            self.assertGreater(icon_size.width(), 0)
            self.assertGreater(icon_size.height(), 0)

    def test_thumbnail_stays_with_image_when_reordered(self):
        self.dialog.list_widget.setCurrentRow(0)
        first_icon_key = self.dialog.list_widget.item(0).icon().cacheKey()

        self.dialog._move_item(1)

        self.assertEqual(
            self.dialog.list_widget.item(1).text(),
            "first.png",
        )
        self.assertEqual(
            self.dialog.list_widget.item(1).icon().cacheKey(), first_icon_key
        )


class TemplateManagerDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QtWidgets.QApplication.instance()
        if cls.application is None:
            cls.application = QtWidgets.QApplication([])

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.folder_path = self.temp_dir.name
        image = QtGui.QImage(24, 16, QtGui.QImage.Format_RGB32)
        image.fill(QtGui.QColor("red"))
        image.save(os.path.join(self.folder_path, "first.png"))

    def tearDown(self):
        self.temp_dir.cleanup()

    def _build_dialog(self, **kwargs):
        return TemplateManagerDialog(self.folder_path, **kwargs)

    def test_construction_updates_hint_and_mark_state(self):
        # 回归：基类提示标签必须存为 self.hint，子类 __init__ 会改写其文本
        dialog = self._build_dialog(current_mark_name="")
        self.assertIn("★", dialog.hint.text())
        self.assertIn("未设置", dialog.mark_status_label.text())
        dialog.close()

    def test_mark_set_callback_receives_stem_and_prefixes_item(self):
        received = []
        dialog = self._build_dialog(
            current_mark_name="",
            on_mark_set=received.append,
        )
        dialog.list_widget.setCurrentRow(0)
        dialog._set_mark(False)

        self.assertEqual(received, ["first"])
        self.assertTrue(dialog.list_widget.item(0).text().startswith("★ "))
        self.assertIn("first", dialog.mark_status_label.text())

        dialog._set_mark(True)
        self.assertEqual(received, ["first", ""])
        self.assertFalse(dialog.list_widget.item(0).text().startswith("★"))
        dialog.close()

    def test_construction_without_mark_shows_star_on_current_mark(self):
        dialog = self._build_dialog(current_mark_name="first")
        self.assertTrue(dialog.list_widget.item(0).text().startswith("★ "))
        self.assertIn("first", dialog.mark_status_label.text())
        self.assertEqual(dialog.precision_btn.text(), "设置识别精度")
        dialog.close()

    def test_manager_layout_has_room_for_toolbar_and_thumbnails(self):
        dialog = self._build_dialog(current_mark_name="first")
        dialog.show()
        self.application.processEvents()

        self.assertGreaterEqual(dialog.width(), 820)
        self.assertGreater(dialog.list_widget.width(), 500)
        self.assertFalse(dialog.list_widget.item(0).icon().isNull())
        self.assertLess(
            dialog.mark_status_label.geometry().right(), dialog.width()
        )
        for widget in (
            dialog.capture_btn,
            dialog.precision_btn,
            dialog.delete_btn,
            dialog.mark_set_btn,
            dialog.mark_clear_btn,
            dialog.mark_status_label,
        ):
            self.assertGreaterEqual(
                widget.width(), widget.sizeHint().width(), widget.text()
            )
        dialog.close()

    def test_precision_dialog_builds_text_validation_settings(self):
        image_path = os.path.join(self.folder_path, "first.png")
        dialog = _TemplatePrecisionDialog(
            image_path,
            "first",
            {"threshold": 0.8, "flag": "start"},
        )
        dialog.match_threshold.setValue(92)
        dialog.text_check.setChecked(True)
        dialog.text_region = [2, 3, 10, 8]
        dialog.text_threshold.setValue(97)

        settings = dialog.settings()

        self.assertEqual(settings["threshold"], 0.92)
        self.assertTrue(settings["strict_match"])
        self.assertEqual(settings["text_region"], [2, 3, 10, 8])
        self.assertEqual(settings["text_similarity_threshold"], 0.97)
        self.assertEqual(settings["pixel_threshold"], 1.0)
        self.assertEqual(settings["edge_threshold"], 0.0)
        dialog.close()

    def test_precision_dialog_requires_text_region_when_enabled(self):
        dialog = _TemplatePrecisionDialog(
            os.path.join(self.folder_path, "first.png"), "first", {}
        )
        dialog.text_check.setChecked(True)

        with self.assertRaises(ValueError):
            dialog.settings()
        dialog.close()


if __name__ == "__main__":
    unittest.main()
