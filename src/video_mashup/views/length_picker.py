from PySide6.QtWidgets import (
    QAbstractSpinBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QWidget,
)


class LengthPicker(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        self.setLayout(row)
        row.addWidget(QLabel("Length"))
        self._add_preset(row=row, seconds=30)
        self._add_preset(row=row, seconds=60)
        self._add_preset(row=row, seconds=90)
        self._add_preset(row=row, seconds=120)
        self._length = QSpinBox()
        self._length.setObjectName("seamless_length")
        self._length.setRange(5, 3600)
        self._length.setValue(30)
        self._length.setSuffix(" s")
        self._length.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self._length.setMinimumWidth(72)
        row.addWidget(self._length)
        row.addStretch()

    def seconds(self) -> float:
        value = self._length.value()
        return float(value)

    def set_seconds(self, *, seconds: int) -> None:
        self._length.setValue(seconds)

    def _add_preset(self, *, row: QHBoxLayout, seconds: int) -> None:
        label = f"{seconds}s"
        button = QPushButton(label)
        name = f"length_preset_{seconds}"
        button.setObjectName(name)
        button.clicked.connect(self._preset_chooser(seconds=seconds))
        row.addWidget(button)

    def _preset_chooser(self, *, seconds: int):
        def choose() -> None:
            self.set_seconds(seconds=seconds)
        return choose
