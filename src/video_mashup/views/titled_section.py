from PySide6.QtWidgets import QGroupBox, QLayout, QVBoxLayout, QWidget


class TitledSection(QGroupBox):
    def __init__(self, *, title: str, parent: QWidget | None = None) -> None:
        super().__init__(title, parent)
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 10, 8, 8)
        layout.setSpacing(6)
        self.setLayout(layout)

    def add(self, *, widget: QWidget, stretch: int = 0) -> None:
        layout = self.layout()
        layout.addWidget(widget, stretch)

    def add_row(self, *, row: QLayout) -> None:
        layout = self.layout()
        layout.addLayout(row)

    @classmethod
    def around(
        cls, *, title: str, widgets: tuple[QWidget, ...], stretch: int = 0, stretch_at: int | None = None,
    ) -> "TitledSection":
        section = cls(title=title)
        chosen = stretch_at
        if chosen is None:
            chosen = len(widgets) - 1
        index = 0
        for widget in widgets:
            widget_stretch = 0
            if index == chosen:
                widget_stretch = stretch
            section.add(widget=widget, stretch=widget_stretch)
            index = index + 1
        return section

    @classmethod
    def place_around(
        cls, *, layout, title: str, widgets: tuple[QWidget, ...], stretch: int = 0,
        section_stretch: int = 0, stretch_at: int | None = None,
    ) -> "TitledSection":
        section = cls.around(title=title, widgets=widgets, stretch=stretch, stretch_at=stretch_at)
        layout.addWidget(section, section_stretch)
        return section
