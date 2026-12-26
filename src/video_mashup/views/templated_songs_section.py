from PySide6.QtWidgets import QLabel, QTableWidget, QVBoxLayout, QWidget

from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.song_group_table import SongGroupTable


class TemplatedSongsSection(QWidget):
    def __init__(self, *, on_group_selected=None) -> None:
        super().__init__()
        self._groups: tuple[SongGroup, ...] = ()
        self._on_group_selected = on_group_selected
        self._build()
        empty: tuple[SongGroup, ...] = ()
        self.set_song_groups(song_groups=empty)

    def set_song_groups(self, *, song_groups: tuple[SongGroup, ...]) -> None:
        templated: list[SongGroup] = []
        for group in song_groups:
            if group.has_template is True:
                templated.append(group)
        self._groups = tuple(templated)
        count = len(self._groups)
        self._label.setText(f"Songs with templates ({count})")
        builder = SongGroupTable()
        builder.fill(table=self._table, groups=self._groups)
        has_rows = count > 0
        self._table.setVisible(has_rows)
        self._empty.setVisible(has_rows is False)

    def clear_selection(self) -> None:
        self._table.blockSignals(True)
        self._table.clearSelection()
        model = self._table.selectionModel()
        model.clearCurrentIndex()
        self._table.blockSignals(False)

    def selected_group(self) -> SongGroup | None:
        items = self._table.selectedItems()
        if len(items) == 0:
            return None
        row = self._table.currentRow()
        if row < 0 or row >= len(self._groups):
            return None
        return self._groups[row]

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.setLayout(layout)
        self._label = QLabel("Songs with templates (0)")
        self._label.setObjectName("templated_songs_label")
        layout.addWidget(self._label)
        builder = SongGroupTable()
        self._table = builder.build(
            object_name="templated_song_table", minimum_height=90, maximum_height=150,
        )
        self._table.itemSelectionChanged.connect(self._on_selection)
        layout.addWidget(self._table)
        self._empty = QLabel("No songs with templates yet.")
        self._empty.setObjectName("templated_songs_empty")
        self._empty.setEnabled(False)
        layout.addWidget(self._empty)

    def _on_selection(self) -> None:
        group = self.selected_group()
        if group is None:
            return
        if self._on_group_selected is None:
            return
        self._on_group_selected()
