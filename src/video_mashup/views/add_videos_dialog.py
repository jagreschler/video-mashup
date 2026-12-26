from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QHBoxLayout, QLineEdit, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget,
)

from video_mashup.value_objects.cached_video import CachedVideo


class AddVideosDialog(QDialog):
    def __init__(
        self, *, videos: tuple[CachedVideo, ...], already_selected: tuple[str, ...] = (),
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add videos")
        self.setModal(True)
        self._videos = videos
        self._checked = set(already_selected)
        self._filling = False
        self._build()
        self._show_matches(query="")

    def selected_paths(self) -> tuple[str, ...]:
        paths = list(self._checked)
        paths.sort()
        return tuple(paths)

    def _build(self) -> None:
        layout = QVBoxLayout()
        self.setLayout(layout)
        self._search = QLineEdit()
        self._search.setObjectName("video_search")
        self._search.setPlaceholderText("Search videos...")
        self._search.textChanged.connect(self._on_search)
        layout.addWidget(self._search)
        self._list = QListWidget()
        self._list.setObjectName("video_choices")
        self._list.itemChanged.connect(self._on_item)
        layout.addWidget(self._list)
        buttons = QHBoxLayout()
        add = QPushButton("Add")
        add.setObjectName("add_confirm")
        add.clicked.connect(self.accept)
        cancel = QPushButton("Cancel")
        cancel.setObjectName("add_cancel")
        cancel.clicked.connect(self.reject)
        buttons.addWidget(add)
        buttons.addWidget(cancel)
        layout.addLayout(buttons)

    def _on_search(self, text: str) -> None:
        self._show_matches(query=text)

    def _on_item(self, item: QListWidgetItem) -> None:
        if self._filling is True:
            return
        path = item.text()
        checked = item.checkState() == Qt.CheckState.Checked
        if checked is True:
            self._checked.add(path)
            return
        self._checked.discard(path)

    def _show_matches(self, *, query: str) -> None:
        needle = query.casefold()
        self._filling = True
        self._list.clear()
        for video in self._videos:
            if self._matches(video=video, needle=needle) is False:
                continue
            item = QListWidgetItem(video.path)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            if video.path in self._checked:
                item.setCheckState(Qt.CheckState.Checked)
            else:
                item.setCheckState(Qt.CheckState.Unchecked)
            self._list.addItem(item)
        self._filling = False

    def _matches(self, *, video: CachedVideo, needle: str) -> bool:
        path = video.path.casefold()
        if needle in path:
            return True
        group = video.group
        if group is None:
            group = ""
        lowered = group.casefold()
        return needle in lowered
