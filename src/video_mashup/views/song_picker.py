from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QHeaderView, QLabel, QLineEdit,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from video_mashup.presenters.format_length import FormatLength
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.style_templated_song_row import StyleTemplatedSongRow


class SongPicker(QWidget):
    def __init__(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        super().__init__()
        self._groups = song_groups
        self._visible: tuple[SongGroup, ...] = ()
        self._build()
        self._show_matches(query="")

    def selected_song_name(self) -> str | None:
        name = self._version.currentData()
        return name

    def set_song_groups(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        self._groups = song_groups
        query = self._search.text()
        self._show_matches(query=query)

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.setLayout(layout)
        self._search = QLineEdit()
        self._search.setObjectName("song_search")
        self._search.setPlaceholderText("Search songs...")
        self._search.textChanged.connect(self._on_search)
        layout.addWidget(self._search)
        self._table = self._song_table()
        layout.addWidget(self._table, 1)
        self._advanced_toggle = QCheckBox("Advanced")
        self._advanced_toggle.setObjectName("advanced_toggle")
        self._advanced_toggle.toggled.connect(self._on_advanced)
        layout.addWidget(self._advanced_toggle)
        self._panel = self._advanced_panel()
        layout.addWidget(self._panel)

    def _song_table(self) -> QTableWidget:
        table = QTableWidget(0, 2)
        table.setObjectName("song_table")
        table.setMinimumHeight(180)
        table.setHorizontalHeaderLabels(["Song", "Length"])
        table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        vertical = table.verticalHeader()
        vertical.setVisible(False)
        header = table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        table.itemSelectionChanged.connect(self._on_selection)
        return table

    def _advanced_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("advanced_panel")
        panel_layout = QVBoxLayout()
        panel_layout.setContentsMargins(0, 0, 0, 0)
        panel.setLayout(panel_layout)
        panel_layout.addWidget(QLabel("Version"))
        self._version = QComboBox()
        self._version.setObjectName("song_version")
        panel_layout.addWidget(self._version)
        panel.setVisible(False)
        return panel

    def _on_search(self, text: str) -> None:
        self._show_matches(query=text)

    def _on_advanced(self, checked: bool) -> None:
        if checked is True:
            self._panel.setVisible(True)
            return
        self._panel.setVisible(False)

    def _on_selection(self) -> None:
        self._fill_versions()

    def _show_matches(self, *, query: str) -> None:
        needle = query.casefold()
        matched: list[SongGroup] = []
        for group in self._groups:
            if self._matches(group=group, needle=needle) is True:
                matched.append(group)
        self._visible = tuple(matched)
        self._fill_table()

    def _matches(self, *, group: SongGroup, needle: str) -> bool:
        title = group.title.casefold()
        if needle in title:
            return True
        for version in group.versions:
            name = version.name.casefold()
            if needle in name:
                return True
        return False

    def _fill_table(self) -> None:
        self._table.setRowCount(0)
        formatter = FormatLength()
        for group in self._visible:
            row = self._table.rowCount()
            self._table.insertRow(row)
            title_item = QTableWidgetItem(group.title)
            title_item.setTextAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            length = formatter.call(seconds=group.default_song.duration_seconds)
            length_item = QTableWidgetItem(length)
            length_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self._table.setItem(row, 0, title_item)
            self._table.setItem(row, 1, length_item)
            if group.has_template is True:
                styler = StyleTemplatedSongRow()
                styler.call(title_item=title_item, length_item=length_item)
        if len(self._visible) == 0:
            self._version.clear()
            return
        self._table.selectRow(0)
        self._fill_versions()

    def _fill_versions(self) -> None:
        row = self._table.currentRow()
        if row < 0 or row >= len(self._visible):
            self._version.clear()
            return
        group = self._visible[row]
        self._version.clear()
        formatter = FormatLength()
        for version in group.versions:
            length = formatter.call(seconds=version.duration_seconds)
            label = f"{version.name} ({length})"
            self._version.addItem(label, version.name)
        index = self._version.findData(group.default_song.name)
        if index >= 0:
            self._version.setCurrentIndex(index)
