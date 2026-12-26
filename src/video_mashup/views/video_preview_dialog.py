from pathlib import Path

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import QDialog, QLabel, QListWidget, QListWidgetItem, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.read_video_thumbnail import ReadVideoThumbnail
from video_mashup.presenters.format_amount import FormatAmount
from video_mashup.views.preview_thumbnail_icon import PreviewThumbnailIcon


class VideoPreviewDialog(QDialog):
    def __init__(
        self, *, paths: tuple[str, ...], read_thumbnail=None, parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Selected videos")
        self.setModal(True)
        self.resize(640, 520)
        self.setMinimumSize(420, 320)
        if read_thumbnail is None:
            reader = ReadVideoThumbnail()
            read_thumbnail = reader.call
        self._read_thumbnail = read_thumbnail
        self._icons = PreviewThumbnailIcon()
        self._next_index = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._load_batch)
        self._build(paths=paths)
        self._timer.start(0)

    def load_all_thumbnails(self) -> None:
        count = self._list.count()
        while self._next_index < count:
            self._load_one()
        self._timer.stop()

    def done(self, result: int) -> None:
        self._timer.stop()
        super().done(result)

    def closeEvent(self, event) -> None:
        self._timer.stop()
        super().closeEvent(event)

    def _build(self, *, paths: tuple[str, ...]) -> None:
        layout = QVBoxLayout()
        self.setLayout(layout)
        amount = FormatAmount()
        count = amount.call(count=len(paths), singular="video", plural="videos")
        self._count = QLabel(count)
        self._count.setObjectName("preview_count")
        layout.addWidget(self._count)
        self._list = QListWidget()
        self._list.setObjectName("preview_list")
        self._configure_list()
        for path in paths:
            item = self._item(path=path)
            self._list.addItem(item)
        layout.addWidget(self._list, 1)
        close = QPushButton("Close")
        close.setObjectName("preview_close")
        close.clicked.connect(self.accept)
        layout.addWidget(close)

    def _configure_list(self) -> None:
        self._list.setViewMode(QListWidget.ViewMode.IconMode)
        self._list.setResizeMode(QListWidget.ResizeMode.Adjust)
        self._list.setMovement(QListWidget.Movement.Static)
        self._list.setWrapping(True)
        self._list.setWordWrap(True)
        icon_size = QSize(160, 90)
        self._list.setIconSize(icon_size)
        grid_size = QSize(188, 134)
        self._list.setGridSize(grid_size)
        self._list.setSpacing(8)
        self._list.setUniformItemSizes(True)

    def _item(self, *, path: str) -> QListWidgetItem:
        item = QListWidgetItem()
        file_path = Path(path)
        item.setText(file_path.name)
        item.setData(Qt.ItemDataRole.UserRole, path)
        item.setToolTip(path)
        placeholder = self._icons.placeholder()
        item.setIcon(placeholder)
        return item

    def _load_batch(self) -> None:
        loaded = 0
        count = self._list.count()
        while loaded < 4 and self._next_index < count:
            self._load_one()
            loaded = loaded + 1
        if self._next_index >= count:
            self._timer.stop()

    def _load_one(self) -> None:
        item = self._list.item(self._next_index)
        self._next_index = self._next_index + 1
        if item is None:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        payload = self._read_thumbnail(path=path)
        if payload is None:
            return
        icon = self._icons.from_jpeg(payload=payload)
        if icon is None:
            return
        item.setIcon(icon)
