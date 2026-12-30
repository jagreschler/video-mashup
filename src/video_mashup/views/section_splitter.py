from PySide6.QtCore import Qt
from PySide6.QtGui import QShowEvent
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
        self._stretch: list[int] = []
        self._sized = False

    def add(self, *, widget: QWidget, stretch: int = 0) -> None:
        self.addWidget(widget)
        index = self.count() - 1
        self.setStretchFactor(index, stretch)
        self._stretch.append(stretch)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if self._sized is True:
            return
        if self.height() <= 0:
            return
        self._sized = True
        self._apply_hint_sizes()

    def _apply_hint_sizes(self) -> None:
        count = self.count()
        if count == 0:
            return
        handles = self.handleWidth() * (count - 1)
        available = self.height() - handles
        if available <= 0:
            return
        hints: list[int] = []
        index = 0
        while index < count:
            widget = self.widget(index)
            hint = widget.sizeHint().height()
            hints.append(hint)
            index = index + 1
        sizes = self._sizes_from_hints(hints=hints, available=available)
        self.setSizes(sizes)

    def _sizes_from_hints(self, *, hints: list[int], available: int) -> list[int]:
        fixed = 0
        stretch_total = 0
        index = 0
        for hint in hints:
            stretch = self._stretch[index]
            if stretch == 0:
                fixed = fixed + hint
            else:
                stretch_total = stretch_total + stretch
            index = index + 1
        if stretch_total == 0:
            sizes = list(hints)
            return sizes
        remaining = available - fixed
        if remaining < 0:
            remaining = 0
        sizes = []
        index = 0
        stretch_hints = 0
        for hint in hints:
            if self._stretch[index] > 0:
                stretch_hints = stretch_hints + hint
            index = index + 1
        extra = remaining - stretch_hints
        index = 0
        for hint in hints:
            stretch = self._stretch[index]
            if stretch == 0:
                sizes.append(hint)
            elif extra >= 0:
                share = hint + extra * stretch // stretch_total
                sizes.append(share)
            elif stretch_hints > 0:
                share = remaining * hint // stretch_hints
                sizes.append(share)
            else:
                sizes.append(0)
            index = index + 1
        leftover = available - sum(sizes)
        if leftover != 0:
            last = len(sizes) - 1
            while last >= 0:
                if self._stretch[last] > 0:
                    sizes[last] = sizes[last] + leftover
                    break
                last = last - 1
        return sizes
