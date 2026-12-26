from PySide6.QtWidgets import QHBoxLayout, QLabel, QProgressBar, QWidget


class StatusBar(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QHBoxLayout()
        layout.setContentsMargins(8, 4, 8, 4)
        self.setLayout(layout)
        self._label = QLabel("Ready")
        self._label.setObjectName("status_bar_label")
        layout.addWidget(self._label, 1)
        self._progress = QProgressBar()
        self._progress.setObjectName("status_bar_progress")
        self._progress.setMaximumWidth(160)
        self._progress.setTextVisible(False)
        self._progress.setVisible(False)
        layout.addWidget(self._progress)

    def start(self, *, label: str, total: int = 0) -> None:
        self._label.setText(label)
        self._show_progress(done=0, total=total)

    def update_progress(self, *, done: int, total: int, label: str) -> None:
        self._label.setText(label)
        self._show_progress(done=done, total=total)

    def finish(self, *, label: str = "Ready") -> None:
        self._label.setText(label)
        self._progress.setVisible(False)

    def _show_progress(self, *, done: int, total: int) -> None:
        self._progress.setVisible(True)
        if total <= 0:
            self._progress.setRange(0, 0)
            return
        self._progress.setRange(0, total)
        self._progress.setValue(done)
