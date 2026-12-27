from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QRadioButton, QWidget


class ShapeChoice(QWidget):
    def __init__(self, *, landscape_name: str, portrait_name: str) -> None:
        super().__init__()
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.setLayout(row)
        self._landscape = QRadioButton("Landscape")
        self._landscape.setObjectName(landscape_name)
        self._landscape.setChecked(True)
        self._portrait = QRadioButton("Portrait")
        self._portrait.setObjectName(portrait_name)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        self._group.addButton(self._landscape)
        self._group.addButton(self._portrait)
        row.addWidget(QLabel("Orientation"))
        row.addWidget(self._landscape)
        row.addWidget(self._portrait)
        row.addStretch()

    def orientation(self) -> str:
        if self._portrait.isChecked() is True:
            return "portrait"
        return "landscape"
