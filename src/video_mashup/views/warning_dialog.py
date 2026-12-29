from PySide6.QtWidgets import QMessageBox, QWidget


class WarningDialog:
    def __init__(self) -> None:
        self._parent: QWidget | None = None

    def bind(self, *, parent: QWidget) -> None:
        self._parent = parent

    def call(self, message: str) -> None:
        parent = self._parent
        box = QMessageBox(parent)
        box.setWindowTitle("Video Mash-up")
        box.setIcon(QMessageBox.Icon.Warning)
        box.setText(message)
        box.exec()
