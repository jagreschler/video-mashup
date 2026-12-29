from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel, QLineEdit, QSizePolicy, QVBoxLayout, QWidget

from video_mashup.presenters.format_length import FormatLength
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.section_splitter import SectionSplitter
from video_mashup.views.song_group_table import SongGroupTable
from video_mashup.views.templated_songs_section import TemplatedSongsSection


class SongPicker(QWidget):
    def __init__(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        super().__init__()
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setSizePolicy(policy)
        self._groups = song_groups
        self._visible: tuple[SongGroup, ...] = ()
        self._build()
        self._templated.set_song_groups(song_groups=song_groups)
        self._show_matches(query="")

    def selected_song_name(self) -> str | None:
        name = self._version.currentData()
        return name

    def set_song_groups(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        self._groups = song_groups
        self._templated.set_song_groups(song_groups=song_groups)
        query = self._search.text()
        self._show_matches(query=query)

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        self.setLayout(layout)
        splitter = SectionSplitter(object_name="song_lists")
        self._templated = TemplatedSongsSection(on_group_selected=self._on_templated)
        splitter.add(widget=self._templated, stretch=1)
        songs_pane = QWidget()
        songs_layout = QVBoxLayout()
        songs_layout.setContentsMargins(0, 0, 0, 0)
        songs_layout.setSpacing(2)
        songs_pane.setLayout(songs_layout)
        songs_layout.addWidget(QLabel("All songs"))
        self._search = QLineEdit()
        self._search.setObjectName("song_search")
        self._search.setPlaceholderText("Search songs...")
        self._search.textChanged.connect(self._on_search)
        songs_layout.addWidget(self._search)
        builder = SongGroupTable()
        self._table = builder.build(object_name="song_table", minimum_height=180)
        self._table.itemSelectionChanged.connect(self._on_selection)
        songs_layout.addWidget(self._table, 1)
        self._advanced_toggle = QCheckBox("Advanced")
        self._advanced_toggle.setObjectName("advanced_toggle")
        self._advanced_toggle.toggled.connect(self._on_advanced)
        songs_layout.addWidget(self._advanced_toggle)
        self._panel = self._advanced_panel()
        songs_layout.addWidget(self._panel)
        splitter.add(widget=songs_pane, stretch=1)
        splitter.prefer(sizes=(230, 276), ready_height=400)
        layout.addWidget(splitter, 1)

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

    def _on_templated(self) -> None:
        group = self._templated.selected_group()
        if group is None:
            return
        self._clear_table_selection()
        self._fill_versions(group=group)

    def _on_selection(self) -> None:
        items = self._table.selectedItems()
        if len(items) == 0:
            return
        self._templated.clear_selection()
        row = self._table.currentRow()
        if row < 0 or row >= len(self._visible):
            return
        group = self._visible[row]
        self._fill_versions(group=group)

    def _clear_table_selection(self) -> None:
        self._table.blockSignals(True)
        self._table.clearSelection()
        model = self._table.selectionModel()
        model.clearCurrentIndex()
        self._table.blockSignals(False)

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
        builder = SongGroupTable()
        builder.fill(table=self._table, groups=self._visible)
        if len(self._visible) == 0:
            self._version.clear()
            return
        self._table.selectRow(0)
        group = self._visible[0]
        self._fill_versions(group=group)

    def _fill_versions(self, *, group: SongGroup) -> None:
        self._version.clear()
        formatter = FormatLength()
        for version in group.versions:
            length = formatter.call(seconds=version.duration_seconds)
            label = f"{version.name} ({length})"
            self._version.addItem(label, version.name)
        index = self._version.findData(group.default_song.name)
        if index >= 0:
            self._version.setCurrentIndex(index)
