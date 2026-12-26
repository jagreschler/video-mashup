from PySide6.QtWidgets import QMessageBox, QWidget


class ConfirmDialog:
    def call(self, *, parent: QWidget, message: str, button: str) -> bool:
        box = QMessageBox(parent)
        box.setWindowTitle("Video Mash-up")
        box.setText(message)
        confirm = box.addButton(button, QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Cancel", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        clicked = box.clickedButton()
        return clicked is confirm
