from PySide6.QtCore import Qt
from PySide6.QtWidgets import QSplitter, QWidget


class SectionSplitter(QSplitter):
    def __init__(self, *, object_name: str, parent: QWidget | None = None) -> None:
        super().__init__(Qt.Orientation.Vertical, parent)
        self.setObjectName(object_name)
        self.setChildrenCollapsible(False)
        self.setHandleWidth(8)
        self.setOpaqueResize(True)
        handle_style = (
            "QSplitter::handle:vertical {"
            "background: #bdbdbd;"
            "border-top: 1px solid #7a7a7a;"
            "border-bottom: 1px solid #7a7a7a;"
            "}"
        )
        self.setStyleSheet(handle_style)

    def add(self, *, widget: QWidget, stretch: int = 0) -> None:
        self.addWidget(widget)
        index = self.count() - 1
        self.setStretchFactor(index, stretch)
