from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QListWidget, QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)


class _FolderList(QListWidget):
    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        height = self.minimumHeight()
        hint.setHeight(height)
        return hint


class PhotoFolderList(QWidget):
    def __init__(self, *, choose_folder=None, on_changed=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._choose_folder = choose_folder
        self._on_changed = on_changed
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._list = _FolderList()
        self._list.setObjectName("photo_folder_list")
        minimum = self._two_row_height()
        self._list.setMinimumHeight(minimum)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._list.setSizePolicy(policy)
        layout.addWidget(self._list, 1)
        buttons = QHBoxLayout()
        add = QPushButton("Add Folder…")
        add.setObjectName("add_photo_folder")
        add.clicked.connect(self._add)
        buttons.addWidget(add)
        remove = QPushButton("Remove Selected")
        remove.setObjectName("remove_photo_folder")
        remove.clicked.connect(self._remove)
        buttons.addWidget(remove)
        buttons.addStretch()
        layout.addLayout(buttons)

    def folders(self) -> tuple[str, ...]:
        found: list[str] = []
        count = self._list.count()
        index = 0
        while index < count:
            item = self._list.item(index)
            if item is None:
                index = index + 1
                continue
            found.append(item.text())
            index = index + 1
        return tuple(found)

    def set_folders(self, *, folders: tuple[str, ...]) -> None:
        self._list.clear()
        for folder in folders:
            self._list.addItem(folder)

    def _two_row_height(self) -> int:
        self._list.addItem(" ")
        row = self._list.sizeHintForRow(0)
        self._list.takeItem(0)
        frame = self._list.frameWidth() * 2
        height = row * 2 + frame
        return height

    def _add(self) -> None:
        path = ""
        if self._choose_folder is not None:
            path = self._choose_folder()
        else:
            path = QFileDialog.getExistingDirectory(self, "Choose photo folder")
        if path is None:
            return
        if path == "":
            return
        existing = self.folders()
        if path in existing:
            return
        self._list.addItem(path)
        self._notify()

    def _remove(self) -> None:
        row = self._list.currentRow()
        if row < 0:
            return
        taken = self._list.takeItem(row)
        if taken is None:
            return
        self._notify()

    def _notify(self) -> None:
        if self._on_changed is None:
            return
        self._on_changed()
