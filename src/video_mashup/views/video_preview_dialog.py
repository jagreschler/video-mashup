from PySide6.QtWidgets import QDialog, QLabel, QListWidget, QPushButton, QVBoxLayout, QWidget

from video_mashup.presenters.format_amount import FormatAmount


class VideoPreviewDialog(QDialog):
    def __init__(self, *, paths: tuple[str, ...], parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Selected videos")
        self.setModal(True)
        layout = QVBoxLayout()
        self.setLayout(layout)
        amount = FormatAmount()
        count = amount.call(count=len(paths), singular="video", plural="videos")
        self._count = QLabel(count)
        self._count.setObjectName("preview_count")
        layout.addWidget(self._count)
        self._list = QListWidget()
        self._list.setObjectName("preview_list")
        for path in paths:
            self._list.addItem(path)
        layout.addWidget(self._list)
        close = QPushButton("Close")
        close.setObjectName("preview_close")
        close.clicked.connect(self.accept)
        layout.addWidget(close)
