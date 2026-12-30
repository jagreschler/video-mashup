from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QVBoxLayout, QWidget

from video_mashup.queries.load_ui_choices import LoadUiChoices


class ScanGroupPicker(QWidget):
    def __init__(self, *, db_path: str) -> None:
        super().__init__()
        self._db_path = db_path
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._combo = QComboBox()
        self._combo.setObjectName("scan_videos_group")
        self._combo.setEditable(True)
        self._combo.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        line_edit = self._combo.lineEdit()
        if line_edit is not None:
            line_edit.setPlaceholderText("Optional group name...")
        completer = self._combo.completer()
        if completer is not None:
            completer.setCaseSensitivity(Qt.CaseSensitivity.CaseSensitive)
        layout.addWidget(self._combo)
        self.reload()
        self._combo.setCurrentIndex(-1)
        self._combo.setEditText("")

    def group_name(self) -> str | None:
        raw = self._combo.currentText()
        group = raw.strip()
        if group == "":
            return None
        return group

    def reload(self) -> None:
        current = self._combo.currentText()
        loader = LoadUiChoices()
        choices = loader.call(db_path=self._db_path)
        self._combo.clear()
        for name, _count in choices.topics:
            if name == "(ungrouped)":
                continue
            self._combo.addItem(name)
        self._combo.setEditText(current)
