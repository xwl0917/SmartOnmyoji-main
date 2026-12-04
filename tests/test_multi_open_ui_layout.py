# -*- coding: utf-8 -*-
import unittest

from PyQt5 import QtCore, QtWidgets

from modules.ui import Ui_MainWindow


class MultiOpenLayoutTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.application = QtWidgets.QApplication.instance()
        if cls.application is None:
            cls.application = QtWidgets.QApplication([])

    def test_run_button_shares_count_and_interval_row(self):
        window = QtWidgets.QMainWindow()
        ui = Ui_MainWindow()
        ui.setupUi(window)
        window.show()
        self.application.processEvents()

        controls = (
            ui.label_multi_open_count,
            ui.multi_open_count,
            ui.label_multi_open_interval,
            ui.multi_open_interval,
            ui.btn_multi_open,
        )
        center_y = [
            widget.mapTo(ui.groupBox_2, widget.rect().center()).y()
            for widget in controls
        ]
        self.assertLessEqual(max(center_y) - min(center_y), 2)

        v5_y = ui.multi_open_use_v5.mapTo(
            ui.groupBox_2, ui.multi_open_use_v5.rect().center()
        ).y()
        self.assertGreater(v5_y, center_y[0])
        window.close()


if __name__ == "__main__":
    unittest.main()
