# -*- coding: utf-8 -*-
"""图片识别顺序设置与模板图片管理对话框。"""
import json
import os
import tempfile

import cv2
import numpy as np
from PyQt5 import QtCore, QtGui, QtWidgets

from modules.ModuleFlowBody import (
    FLOW_BODY_FILE,
    find_flow_references,
    load_flow_config,
    remove_flow_steps,
    validate_flow_nodes,
)
from modules.ModuleGetTargetInfo import (
    apply_image_order,
    list_target_image_files,
    load_image_order,
    remove_image_order_entry,
    save_image_order,
)
from modules.ModuleTemplateCapture import (
    _RegionSelectLabel,
    TemplateCaptureDialog,
    capture_screen_image,
    read_img_pos_entry,
    remove_img_pos_entry,
    sanitize_image_name,
    update_img_pos_entry,
)


def _is_valid_text_region(region):
    return (
        isinstance(region, list)
        and len(region) == 4
        and all(
            not isinstance(value, bool) and isinstance(value, int)
            for value in region
        )
        and region[0] >= 0
        and region[1] >= 0
        and region[2] > 0
        and region[3] > 0
    )


def _threshold_percent(value, default):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        value = default
    return min(100.0, max(50.0, float(value) * 100.0))


class _CaptureScreenThread(QtCore.QThread):
    captured = QtCore.pyqtSignal(object, str)
    failed = QtCore.pyqtSignal(str)

    def __init__(self, connect_mod, hwnd, parent=None):
        super(_CaptureScreenThread, self).__init__(parent)
        self.connect_mod = connect_mod
        self.hwnd = hwnd

    def run(self):
        try:
            image, source = capture_screen_image(self.connect_mod, self.hwnd)
        except Exception as error:
            self.failed.emit(str(error) or error.__class__.__name__)
            return
        self.captured.emit(image, source)


class _TextRegionPickerDialog(QtWidgets.QDialog):
    def __init__(self, image_path, parent=None):
        super(_TextRegionPickerDialog, self).__init__(parent)
        self.setWindowTitle("选择文字区域")
        self.selection = None

        layout = QtWidgets.QVBoxLayout(self)
        hint = QtWidgets.QLabel(
            "拖动框选需要区分的文字或数字；尽量只框文字，避免包含大块背景。"
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        try:
            image = cv2.imdecode(
                np.fromfile(image_path, dtype=np.uint8), cv2.IMREAD_GRAYSCALE
            )
        except OSError as error:
            raise ValueError("读取模板图片失败：%s" % error)
        if image is None or image.size == 0:
            raise ValueError("模板图片无法读取：%s" % image_path)

        self.region_label = _RegionSelectLabel()
        self.region_label.set_capture_image(image, max_size=(760, 420))
        self.region_label.selection_changed.connect(self._on_selection_changed)
        layout.addWidget(self.region_label, 0, QtCore.Qt.AlignCenter)

        self.selection_label = QtWidgets.QLabel("尚未选择区域")
        layout.addWidget(self.selection_label)

        button_row = QtWidgets.QHBoxLayout()
        button_row.addStretch(1)
        confirm_btn = QtWidgets.QPushButton("确定")
        cancel_btn = QtWidgets.QPushButton("取消")
        confirm_btn.clicked.connect(self._accept_selection)
        cancel_btn.clicked.connect(self.reject)
        button_row.addWidget(confirm_btn)
        button_row.addWidget(cancel_btn)
        layout.addLayout(button_row)
        self.setMinimumSize(500, 300)

    def _on_selection_changed(self, selection):
        if selection is None:
            self.selection = None
            self.selection_label.setText("尚未选择区域")
            return
        x1, y1, x2, y2 = selection
        width, height = x2 - x1, y2 - y1
        if width < 8 or height < 8:
            self.selection = None
            self.selection_label.setText("区域太小，请重新框选（至少 8×8 像素）")
            return
        self.selection = [x1, y1, width, height]
        self.selection_label.setText(
            "选区：x=%d，y=%d，宽=%d，高=%d"
            % (x1, y1, width, height)
        )

    def _accept_selection(self):
        if self.selection is None:
            QtWidgets.QMessageBox.information(
                self, "尚未选择", "请先拖动鼠标框选文字区域。"
            )
            return
        self.accept()


class _TemplatePrecisionDialog(QtWidgets.QDialog):
    def __init__(self, image_path, image_name, entry, parent=None):
        super(_TemplatePrecisionDialog, self).__init__(parent)
        self.image_path = image_path
        self.image_name = image_name
        self.entry = entry
        self.text_region = entry.get("text_region")
        self.setWindowTitle("设置识别精度")
        self.setMinimumWidth(420)

        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel("模板：%s" % image_name))

        self.match_threshold = QtWidgets.QDoubleSpinBox()
        self.match_threshold.setRange(50, 100)
        self.match_threshold.setDecimals(0)
        self.match_threshold.setSuffix("%")
        self.match_threshold.setValue(
            _threshold_percent(entry.get("threshold", 0.80), 0.80)
        )
        match_row = QtWidgets.QFormLayout()
        match_row.addRow("整体匹配阈值：", self.match_threshold)
        layout.addLayout(match_row)

        self.text_check = QtWidgets.QCheckBox("启用文字区域校验")
        self.text_check.setChecked(
            entry.get("strict_match") is True
            and _is_valid_text_region(self.text_region)
        )
        layout.addWidget(self.text_check)

        self.text_threshold = QtWidgets.QDoubleSpinBox()
        self.text_threshold.setRange(50, 100)
        self.text_threshold.setDecimals(0)
        self.text_threshold.setSuffix("%")
        self.text_threshold.setValue(
            _threshold_percent(
                entry.get("text_similarity_threshold", 0.95), 0.95
            )
        )
        self.region_label = QtWidgets.QLabel()
        self.select_region_btn = QtWidgets.QPushButton("框选文字区域")
        text_form = QtWidgets.QFormLayout()
        text_form.addRow("文字匹配阈值：", self.text_threshold)
        text_form.addRow("已选区域：", self.region_label)
        text_form.addRow("", self.select_region_btn)
        layout.addLayout(text_form)
        layout.addWidget(
            QtWidgets.QLabel(
                "阈值越高匹配越严格；过高可能因截图缩放或字体渲染差异而漏识别。"
            )
        )

        button_row = QtWidgets.QHBoxLayout()
        button_row.addStretch(1)
        save_btn = QtWidgets.QPushButton("保存")
        cancel_btn = QtWidgets.QPushButton("取消")
        save_btn.clicked.connect(self._accept_settings)
        cancel_btn.clicked.connect(self.reject)
        button_row.addWidget(save_btn)
        button_row.addWidget(cancel_btn)
        layout.addLayout(button_row)

        self.text_check.toggled.connect(self._update_enabled)
        self.select_region_btn.clicked.connect(self._pick_text_region)
        self._update_region_label()
        self._update_enabled()

    def _update_region_label(self):
        if _is_valid_text_region(self.text_region):
            x, y, width, height = self.text_region
            self.region_label.setText(
                "%d, %d, %d×%d" % (x, y, width, height)
            )
        else:
            self.region_label.setText("未选择")

    def _update_enabled(self):
        enabled = self.text_check.isChecked()
        self.text_threshold.setEnabled(enabled)
        self.select_region_btn.setEnabled(enabled)

    def _pick_text_region(self):
        try:
            picker = _TextRegionPickerDialog(self.image_path, self)
        except (OSError, ValueError) as error:
            QtWidgets.QMessageBox.warning(self, "读取失败", str(error))
            return
        if picker.exec_() == QtWidgets.QDialog.Accepted:
            self.text_region = picker.selection
            self._update_region_label()

    def _accept_settings(self):
        try:
            self.settings()
        except ValueError as error:
            QtWidgets.QMessageBox.warning(self, "设置无效", str(error))
            return
        self.accept()

    def settings(self):
        updates = {"threshold": self.match_threshold.value() / 100.0}
        if self.text_check.isChecked():
            if not _is_valid_text_region(self.text_region):
                raise ValueError("启用文字区域校验前，请先框选文字区域。")
            updates.update(
                {
                    "strict_match": True,
                    "pixel_threshold": 1.0,
                    "edge_threshold": 0.0,
                    "text_region": self.text_region,
                    "text_similarity_threshold": (
                        self.text_threshold.value() / 100.0
                    ),
                }
            )
        else:
            for key in (
                "strict_match",
                "pixel_threshold",
                "edge_threshold",
                "text_region",
                "text_similarity_threshold",
            ):
                updates[key] = None
        return updates


class ImageOrderDialog(QtWidgets.QDialog):
    def __init__(self, folder_path, parent=None):
        super(ImageOrderDialog, self).__init__(parent)
        self.folder_path = folder_path
        self.setWindowTitle("图片识别顺序")
        self.resize(560, 600)
        self.setMinimumSize(420, 360)
        if parent is not None and hasattr(parent, "centralwidget"):
            self.setStyleSheet(parent.centralwidget.styleSheet())

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)

        self.hint = QtWidgets.QLabel(
            "拖动列表或使用“上移/下移”调整识别顺序；\n"
            "保存后从下一次开始匹配时生效。新加入的图片默认排在末尾。"
        )
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)

        self.list_widget = QtWidgets.QListWidget()
        self.list_widget.setObjectName("image_order_list")
        self.list_widget.setDragDropMode(QtWidgets.QAbstractItemView.InternalMove)
        self.list_widget.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.list_widget.setAlternatingRowColors(True)
        self.list_widget.setUniformItemSizes(True)
        self.list_widget.setIconSize(QtCore.QSize(44, 34))
        self.list_widget.setSpacing(2)
        layout.addWidget(self.list_widget, 1)

        button_row = QtWidgets.QHBoxLayout()
        button_row.setSpacing(8)
        self.move_up_btn = QtWidgets.QPushButton("上移")
        self.move_down_btn = QtWidgets.QPushButton("下移")
        self.sort_btn = QtWidgets.QPushButton("按文件名排序")
        self.save_btn = QtWidgets.QPushButton("保存")
        self.cancel_btn = QtWidgets.QPushButton("取消")
        self.save_btn.setDefault(True)

        button_row.addWidget(self.move_up_btn)
        button_row.addWidget(self.move_down_btn)
        button_row.addWidget(self.sort_btn)
        button_row.addStretch(1)
        button_row.addWidget(self.save_btn)
        button_row.addWidget(self.cancel_btn)
        layout.addLayout(button_row)

        self.move_up_btn.clicked.connect(lambda: self._move_item(-1))
        self.move_down_btn.clicked.connect(lambda: self._move_item(1))
        self.sort_btn.clicked.connect(self._sort_by_name)
        self.save_btn.clicked.connect(self._save)
        self.cancel_btn.clicked.connect(self.reject)

        self._load_images()

    def _load_images(self):
        if load_image_order(self.folder_path):
            files = apply_image_order(
                self.folder_path, list_target_image_files(self.folder_path)
            )
        else:
            files = list_target_image_files(self.folder_path, natural_sort=True)
        self._populate(files)

    def _populate(self, files):
        self.list_widget.clear()
        for image_path in files:
            relative = os.path.relpath(image_path, self.folder_path).replace("\\", "/")
            item = QtWidgets.QListWidgetItem(relative)
            item.setData(QtCore.Qt.UserRole, relative)
            item.setToolTip(image_path)
            reader = QtGui.QImageReader(image_path)
            reader.setAutoTransform(True)
            source_size = reader.size()
            if source_size.isValid():
                reader.setScaledSize(
                    source_size.scaled(
                        self.list_widget.iconSize(), QtCore.Qt.KeepAspectRatio
                    )
                )
            image = reader.read()
            if not image.isNull():
                item.setIcon(QtGui.QIcon(QtGui.QPixmap.fromImage(image)))
            self.list_widget.addItem(item)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(0)

    def _move_item(self, delta):
        row = self.list_widget.currentRow()
        target = row + delta
        if row < 0 or target < 0 or target >= self.list_widget.count():
            return
        item = self.list_widget.takeItem(row)
        self.list_widget.insertItem(target, item)
        self.list_widget.setCurrentRow(target)

    def _sort_by_name(self):
        self._populate(list_target_image_files(self.folder_path, natural_sort=True))

    def _save(self):
        order = [
            self.list_widget.item(index).data(QtCore.Qt.UserRole)
            for index in range(self.list_widget.count())
        ]
        try:
            save_image_order(self.folder_path, order)
        except Exception as error:
            QtWidgets.QMessageBox.warning(
                self, "保存失败", "无法保存图片识别顺序：\n%s" % error
            )
            return
        self.accept()


def _image_stem(relative_key):
    """从相对路径取文件主名（与 custom_mark_image 下拉框的 name 一致）。"""
    return os.path.splitext(os.path.basename(relative_key))[0]


def _atomic_write_bytes(file_path, content):
    temporary_path = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".template_rename_", suffix=".tmp",
            dir=os.path.dirname(file_path),
        )
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(content)
        os.replace(temporary_path, file_path)
        temporary_path = None
    finally:
        if temporary_path and os.path.exists(temporary_path):
            os.remove(temporary_path)


def _rename_template_image(folder_path, relative_key, requested_name):
    relative_key = str(relative_key or "").replace("\\", "/").strip()
    path_parts = relative_key.split("/")
    if (
        not relative_key
        or os.path.isabs(relative_key)
        or any(part in ("", ".", "..") for part in path_parts)
    ):
        raise ValueError("模板图片路径无效")

    old_stem, extension = os.path.splitext(os.path.basename(relative_key))
    new_stem = sanitize_image_name(requested_name)
    new_relative_key = os.path.join(
        os.path.dirname(relative_key), new_stem + extension
    ).replace("\\", "/")
    old_path = os.path.join(folder_path, *path_parts)
    new_path = os.path.join(folder_path, *new_relative_key.split("/"))
    if not os.path.isfile(old_path):
        raise ValueError("模板图片不存在：%s" % relative_key)
    if os.path.normcase(os.path.abspath(old_path)) == os.path.normcase(
        os.path.abspath(new_path)
    ):
        return relative_key, old_stem, old_stem
    if os.path.exists(new_path):
        raise ValueError("同名模板图片已存在：%s" % new_relative_key)

    original_config = {}
    updated_config = {}

    order_path = os.path.join(folder_path, "img_order.json")
    if os.path.isfile(order_path):
        with open(order_path, "rb") as handle:
            original_config[order_path] = handle.read()
        try:
            order_data = json.loads(
                original_config[order_path].decode("utf-8-sig")
            )
        except (UnicodeError, ValueError) as error:
            raise ValueError("读取 img_order.json 失败：%s" % error)
        if isinstance(order_data, dict):
            order = order_data.get("order", [])
        elif isinstance(order_data, list):
            order = order_data
        else:
            raise ValueError("读取 img_order.json 失败：格式无效")
        if not isinstance(order, list):
            raise ValueError("读取 img_order.json 失败：order 必须是列表")
        order_updated = False
        for index, key in enumerate(order):
            if str(key or "").replace("\\", "/").strip() == relative_key:
                order[index] = new_relative_key
                order_updated = True
        if order_updated:
            updated_config[order_path] = (
                json.dumps(order_data, ensure_ascii=False, indent=2) + "\n"
            ).encode("utf-8")

    pos_path = os.path.join(folder_path, "img_pos.json")
    if os.path.isfile(pos_path):
        with open(pos_path, "rb") as handle:
            original_config[pos_path] = handle.read()
        try:
            pos_data = json.loads(original_config[pos_path].decode("utf-8-sig"))
        except (UnicodeError, ValueError) as error:
            raise ValueError("读取 img_pos.json 失败：%s" % error)
        if not isinstance(pos_data, list):
            raise ValueError("读取 img_pos.json 失败：根节点必须是列表")
        if any(
            isinstance(entry, dict)
            and entry.get("name") == new_stem
            and new_stem != old_stem
            for entry in pos_data
        ):
            raise ValueError("img_pos.json 中已存在同名模板配置：%s" % new_stem)
        pos_updated = False
        for entry in pos_data:
            if isinstance(entry, dict) and entry.get("name") == old_stem:
                entry["name"] = new_stem
                pos_updated = True
        if pos_updated:
            updated_config[pos_path] = (
                json.dumps(pos_data, ensure_ascii=False, indent=4) + "\n"
            ).encode("utf-8")

    flow_path = os.path.join(folder_path, FLOW_BODY_FILE)
    if os.path.isfile(flow_path):
        with open(flow_path, "rb") as handle:
            original_config[flow_path] = handle.read()
        try:
            nodes = load_flow_config(folder_path)
        except ValueError as error:
            raise ValueError("读取 img_flow.json 失败：%s" % error)
        flow_updated = False
        for node in nodes:
            for step in node["steps"]:
                if step["image"] == relative_key:
                    step["image"] = new_relative_key
                    flow_updated = True
        if flow_updated:
            updated_config[flow_path] = (
                json.dumps(
                    {"version": 2, "nodes": validate_flow_nodes(nodes)},
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n"
            ).encode("utf-8")

    os.rename(old_path, new_path)
    written_paths = []
    try:
        for file_path, content in updated_config.items():
            _atomic_write_bytes(file_path, content)
            written_paths.append(file_path)
    except Exception as error:
        rollback_errors = []
        for file_path in reversed(written_paths):
            try:
                _atomic_write_bytes(file_path, original_config[file_path])
            except OSError as rollback_error:
                rollback_errors.append(str(rollback_error))
        try:
            os.rename(new_path, old_path)
        except OSError as rollback_error:
            rollback_errors.append(str(rollback_error))
        if rollback_errors:
            raise OSError(
                "重命名失败且回滚不完整：%s；%s"
                % (error, "；".join(rollback_errors))
            )
        raise

    return new_relative_key, old_stem, new_stem


class TemplateManagerDialog(ImageOrderDialog):
    """模板图片管理：识别顺序、采集、删除、精度、自定义 mark 一站式操作。

    在 ImageOrderDialog 基础上增加：
      - 采集模板：后台抓取目标画面，完成后在主线程打开框选窗口
      - 识别精度：按模板设置整体阈值与文字区域校验
      - 删除选中：删图片文件并同步清理 img_order.json / img_pos.json /
        img_flow.json 中的引用（节点开始图片被引用时阻止删除）
      - 设为/取消 mark：通过 on_mark_set(name_or_empty) 回调写入主窗口的
        隐藏 custom_mark_image 下拉框（配置存储机制不变）
    识别顺序仍由基类在点击“保存”时写入 img_order.json。
    """

    def __init__(self, folder_path, current_mark_name="", on_mark_set=None,
                 capture_source=None, on_capture_saved=None,
                 on_image_renamed=None, parent=None):
        self.current_mark_name = current_mark_name or ""
        self.on_mark_set = on_mark_set
        self.capture_source = capture_source
        self.on_capture_saved = on_capture_saved
        self.on_image_renamed = on_image_renamed
        self._capture_thread = None
        self._capture_in_progress = False
        super(TemplateManagerDialog, self).__init__(folder_path, parent)
        self.setWindowTitle("模板图片管理")
        self.resize(900, 640)
        self.setMinimumSize(820, 560)
        self.hint.setText(
            "缩略图显示在模板名称左侧；拖动列表或使用“上移/下移”调整顺序（点“保存”生效）；\n"
            "采集/删除/mark/识别精度即时生效。★ 为当前自定义 mark 图片。"
        )

        # 在提示与列表之间插入管理工具栏
        toolbar_row = QtWidgets.QHBoxLayout()
        toolbar_row.setSpacing(8)
        self.capture_btn = QtWidgets.QPushButton("采集模板")
        self.precision_btn = QtWidgets.QPushButton("设置识别精度")
        self.delete_btn = QtWidgets.QPushButton("删除选中")
        self.rename_btn = QtWidgets.QPushButton("重命名")
        self.mark_set_btn = QtWidgets.QPushButton("设为mark")
        self.mark_clear_btn = QtWidgets.QPushButton("取消mark")
        self.mark_status_label = QtWidgets.QLabel()
        toolbar_row.addWidget(self.capture_btn)
        toolbar_row.addWidget(self.precision_btn)
        toolbar_row.addWidget(self.delete_btn)
        toolbar_row.addWidget(self.mark_set_btn)
        toolbar_row.addWidget(self.mark_clear_btn)
        toolbar_row.addStretch(1)
        toolbar_row.addWidget(self.mark_status_label)
        self.layout().insertLayout(1, toolbar_row)
        rename_row = QtWidgets.QHBoxLayout()
        rename_row.addWidget(self.rename_btn)
        rename_row.addWidget(
            QtWidgets.QLabel("修改选中模板名称（保留扩展名）")
        )
        rename_row.addStretch(1)
        self.layout().insertLayout(2, rename_row)

        self.capture_btn.clicked.connect(self._on_capture)
        self.precision_btn.clicked.connect(self._configure_precision)
        self.delete_btn.clicked.connect(self._delete_selected)
        self.rename_btn.clicked.connect(self._rename_selected)
        self.mark_set_btn.clicked.connect(lambda: self._set_mark(False))
        self.mark_clear_btn.clicked.connect(lambda: self._set_mark(True))

        self._apply_mark_prefixes()
        self._refresh_mark_status()

    # ---- mark ------------------------------------------------------- #
    def _is_mark_image(self, relative_key):
        return bool(self.current_mark_name) and (
            _image_stem(relative_key) == self.current_mark_name
        )

    def _apply_mark_prefixes(self):
        for index in range(self.list_widget.count()):
            item = self.list_widget.item(index)
            relative = item.data(QtCore.Qt.UserRole)
            prefix = "★ " if self._is_mark_image(relative) else ""
            item.setText(prefix + relative)

    def _refresh_mark_status(self):
        if self.current_mark_name:
            self.mark_status_label.setText(
                "当前自定义mark：%s" % self.current_mark_name
            )
        else:
            self.mark_status_label.setText("当前自定义mark：未设置")

    def _set_mark(self, clear):
        if clear:
            name = ""
        else:
            item = self.list_widget.currentItem()
            if item is None:
                QtWidgets.QMessageBox.information(
                    self, "未选择图片", "请先在列表中选择要设为 mark 的图片。"
                )
                return
            name = _image_stem(item.data(QtCore.Qt.UserRole))
        self.current_mark_name = name
        if self.on_mark_set is not None:
            self.on_mark_set(name)
        self._apply_mark_prefixes()
        self._refresh_mark_status()

    def _rename_selected(self):
        item = self.list_widget.currentItem()
        if item is None:
            QtWidgets.QMessageBox.information(
                self, "未选择图片", "请先在列表中选择要重命名的模板。"
            )
            return

        old_key = item.data(QtCore.Qt.UserRole)
        old_stem = _image_stem(old_key)
        requested_name, accepted = QtWidgets.QInputDialog.getText(
            self,
            "重命名模板",
            "请输入新名称（扩展名保持不变）：",
            QtWidgets.QLineEdit.Normal,
            old_stem,
        )
        if not accepted:
            return

        try:
            new_key, previous_stem, new_stem = _rename_template_image(
                self.folder_path, old_key, requested_name
            )
        except (OSError, ValueError) as error:
            QtWidgets.QMessageBox.warning(
                self, "重命名失败", str(error)
            )
            return
        if new_key == old_key:
            return

        if self.current_mark_name == previous_stem:
            self.current_mark_name = new_stem
            if self.on_mark_set is not None:
                self.on_mark_set(new_stem)
        self._load_images()
        self._apply_mark_prefixes()
        self._refresh_mark_status()
        for index in range(self.list_widget.count()):
            if self.list_widget.item(index).data(QtCore.Qt.UserRole) == new_key:
                self.list_widget.setCurrentRow(index)
                break
        if self.on_image_renamed is not None:
            self.on_image_renamed(self.current_mark_name)
        QtWidgets.QMessageBox.information(
            self, "重命名完成", "模板已重命名为：\n%s" % new_key
        )

    # ---- 采集 ------------------------------------------------------- #
    def _on_capture(self):
        if self.capture_source is None:
            QtWidgets.QMessageBox.warning(
                self, "采集失败", "采集功能未初始化，请重新打开模板管理。"
            )
            return
        try:
            connect_mod, hwnd = self.capture_source()
        except Exception as error:
            print("<br>采集模板：%s" % error)
            QtWidgets.QMessageBox.warning(self, "采集失败", str(error))
            return

        self._capture_in_progress = True
        self.capture_btn.setEnabled(False)
        self.capture_btn.setText("正在截图…")
        self.save_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self._capture_thread = _CaptureScreenThread(connect_mod, hwnd, self)
        self._capture_thread.captured.connect(self._on_capture_ready)
        self._capture_thread.failed.connect(self._on_capture_failed)
        self._capture_thread.finished.connect(self._on_capture_thread_finished)
        self._capture_thread.start()

    def _on_capture_ready(self, image, source):
        dialog = TemplateCaptureDialog(self.folder_path, image, source, self)
        if dialog.exec_() and dialog.saved_path:
            self._load_images()
            if self.on_capture_saved is not None:
                self.on_capture_saved()
            print(
                "<br>采集模板：已保存 [ %s ]%s，开始匹配后生效。"
                % (
                    dialog.saved_path,
                    "，flag 已写入 img_pos.json" if dialog.saved_flag else "",
                )
            )
            QtWidgets.QMessageBox.information(
                self, "采集完成", "已保存模板：\n%s" % dialog.saved_path
            )

    def _on_capture_failed(self, message):
        print("<br>采集模板：%s" % message)
        QtWidgets.QMessageBox.warning(self, "采集失败", message)

    def _on_capture_thread_finished(self):
        self._capture_in_progress = False
        self.capture_btn.setEnabled(True)
        self.capture_btn.setText("采集模板")
        self.save_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        self._capture_thread.deleteLater()
        self._capture_thread = None

    def reject(self):
        if self._capture_in_progress:
            return
        super(TemplateManagerDialog, self).reject()

    def closeEvent(self, event):
        if self._capture_in_progress:
            event.ignore()
            return
        super(TemplateManagerDialog, self).closeEvent(event)

    def _configure_precision(self):
        item = self.list_widget.currentItem()
        if item is None:
            QtWidgets.QMessageBox.information(
                self, "未选择图片", "请先在列表中选择要设置精度的模板。"
            )
            return
        relative = item.data(QtCore.Qt.UserRole)
        image_path = os.path.join(
            self.folder_path, *relative.replace("\\", "/").split("/")
        )
        image_name = _image_stem(relative)
        try:
            entry = read_img_pos_entry(self.folder_path, image_name)
        except ValueError as error:
            QtWidgets.QMessageBox.warning(
                self, "配置读取失败", str(error)
            )
            return
        dialog = _TemplatePrecisionDialog(
            image_path, image_name, entry, self
        )
        if dialog.exec_() != QtWidgets.QDialog.Accepted:
            return
        try:
            update_img_pos_entry(
                self.folder_path, image_name, dialog.settings()
            )
        except (OSError, ValueError) as error:
            QtWidgets.QMessageBox.warning(
                self, "保存失败", "无法保存模板识别精度：\n%s" % error
            )
            return
        QtWidgets.QMessageBox.information(
            self,
            "设置已保存",
            "已保存 [ %s ] 的识别精度设置，下次开始匹配时生效。"
            % image_name,
        )

    # ---- 删除 ------------------------------------------------------- #
    def _delete_selected(self):
        item = self.list_widget.currentItem()
        if item is None:
            QtWidgets.QMessageBox.information(
                self, "未选择图片", "请先在列表中选择要删除的图片。"
            )
            return
        relative = item.data(QtCore.Qt.UserRole)
        image_path = os.path.join(
            self.folder_path, *relative.replace("\\", "/").split("/")
        )

        start_nodes, step_nodes, flow_error = find_flow_references(
            self.folder_path, relative
        )
        if flow_error:
            QtWidgets.QMessageBox.warning(
                self,
                "流程文件异常",
                "img_flow.json 无法解析：%s\n删除后流程中的相关引用将失效。"
                % flow_error,
            )
        elif start_nodes:
            QtWidgets.QMessageBox.warning(
                self,
                "无法删除",
                "图片 [ %s ] 是流程节点的开始图片（节点：%s）。\n"
                "请先在“流程体”页删除或修改这些节点，再删除图片。"
                % (relative, "、".join(start_nodes)),
            )
            return

        message = (
            "确定删除模板图片 [ %s ] 吗？\n"
            "将同时清理 img_pos.json / img_order.json 中的对应条目。"
            % relative
        )
        if step_nodes:
            message += (
                "\n该图片还被流程节点 [ %s ] 的步骤引用，"
                "删除时会自动移除这些步骤。"
                % "、".join(step_nodes)
            )
        answer = QtWidgets.QMessageBox.question(
            self, "删除确认", message,
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        if answer != QtWidgets.QMessageBox.Yes:
            return

        try:
            os.remove(image_path)
        except OSError as error:
            QtWidgets.QMessageBox.warning(
                self, "删除失败", "无法删除图片文件：\n%s" % error
            )
            return
        try:
            remove_image_order_entry(self.folder_path, relative)
            remove_img_pos_entry(self.folder_path, _image_stem(relative))
            if step_nodes:
                remove_flow_steps(self.folder_path, relative)
        except (OSError, ValueError) as error:
            QtWidgets.QMessageBox.warning(
                self, "清理引用失败", "图片已删除，但清理配置时出错：\n%s" % error
            )

        row = self.list_widget.currentRow()
        self.list_widget.takeItem(row)
        if self.list_widget.count():
            self.list_widget.setCurrentRow(min(row, self.list_widget.count() - 1))
