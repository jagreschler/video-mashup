from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QListWidget, QPushButton, QVBoxLayout, QWidget,
)


class PhotoFolderList(QWidget):
    def __init__(self, *, choose_folder=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._choose_folder = choose_folder
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._list = QListWidget()
        self._list.setObjectName("photo_folder_list")
        self._list.setMaximumHeight(36)
        layout.addWidget(self._list)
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

    def _remove(self) -> None:
        row = self._list.currentRow()
        if row < 0:
            return
        taken = self._list.takeItem(row)
        if taken is None:
            return
