from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLineEdit, QPushButton, QWidget


class OutputFolderPicker(QWidget):
    def __init__(
        self, *, initial_folder: str, input_name: str, button_name: str,
        choose_folder=None, parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        resolved = Path(initial_folder).expanduser().resolve()
        self._initial = str(resolved)
        self._choose_folder = choose_folder
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._input = QLineEdit(self._initial)
        self._input.setObjectName(input_name)
        self._input.setPlaceholderText("Choose an output folder...")
        layout.addWidget(self._input)
        button = QPushButton("Choose Folder...")
        button.setObjectName(button_name)
        button.clicked.connect(self._choose)
        layout.addWidget(button)

    def folder(self) -> str:
        raw = self._input.text()
        text = raw.strip()
        if text == "":
            return self._initial
        return text

    def _choose(self) -> None:
        path = ""
        if self._choose_folder is not None:
            path = self._choose_folder()
        else:
            path = QFileDialog.getExistingDirectory(self, "Choose output folder", self.folder())
        if path is None or path == "":
            return
        self._input.setText(path)
