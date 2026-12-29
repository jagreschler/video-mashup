from PySide6.QtCore import Qt
from PySide6.QtGui import QResizeEvent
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
        self._preferred: tuple[int, ...] | None = None
        self._ready_height = 0
        self._moved = False
        self.splitterMoved.connect(self._mark_moved)

    def add(self, *, widget: QWidget, stretch: int = 0, minimum_height: int = 0) -> None:
        if minimum_height > 0:
            widget.setMinimumHeight(minimum_height)
        self.addWidget(widget)
        index = self.count() - 1
        self.setStretchFactor(index, stretch)

    def prefer(self, *, sizes: tuple[int, ...], ready_height: int = 0) -> None:
        self._preferred = sizes
        self._ready_height = ready_height

    def set_sizes(self, *, sizes: tuple[int, ...]) -> None:
        chosen = list(sizes)
        self.setSizes(chosen)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._moved is True or self._preferred is None:
            return
        if self.height() < self._ready_height:
            return
        self.set_sizes(sizes=self._preferred)

    def _mark_moved(self, _pos: int, _index: int) -> None:
        self._moved = True
