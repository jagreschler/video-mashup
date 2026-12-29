from PySide6.QtWidgets import QGroupBox, QHBoxLayout, QVBoxLayout, QWidget


class TitledSection(QGroupBox):
    def __init__(self, *, title: str, parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        layout = QVBoxLayout()
        layout.setContentsMargins(6, 6, 6, 4)
        layout.setSpacing(4)
        self.setLayout(layout)

    def add(self, *, widget: QWidget, stretch: int = 0) -> None:
        layout = self.layout()
        layout.addWidget(widget, stretch)

    def add_row(self, *, row: QHBoxLayout) -> None:
        layout = self.layout()
        layout.addLayout(row)
