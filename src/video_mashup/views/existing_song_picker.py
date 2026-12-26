from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QLabel, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout, QWidget,
)

from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts

_RESULT_LIMIT = 50


class ExistingSongPicker(QWidget):
    def __init__(self, *, db_path: str, on_selection_changed=None) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_selection_changed = on_selection_changed
        self._entries: list[tuple[str, str, str]] = []
        self._build()
        self.reload_songs()

    def reload_songs(self) -> None:
        library = SongLibrary(path=self._db_path)
        songs = library.list_all()
        entries: list[tuple[str, str, str]] = []
        for song in songs:
            label = song.name
            if song.artist != "":
                label = f"{song.artist} - {song.name}"
            entries.append((song.name, song.artist, label))
        self._entries = entries
        has_songs = len(entries) > 0
        self._toggle.blockSignals(True)
        self._toggle.setChecked(has_songs is False)
        self._toggle.blockSignals(False)
        self._apply_mode()
        self._show_matches()

    def is_new_song(self) -> bool:
        checked = self._toggle.isChecked()
        return checked

    def selected_song_name(self) -> str | None:
        if self.is_new_song() is True:
            return None
        item = self._results.currentItem()
        if item is None:
            return None
        name = item.data(Qt.ItemDataRole.UserRole)
        return name

    def selected_song(self) -> SongCuts | None:
        name = self.selected_song_name()
        if name is None:
            return None
        library = SongLibrary(path=self._db_path)
        song = library.find(name=name)
        return song

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.setLayout(layout)
        layout.addWidget(QLabel("Song"))
        self._toggle = QCheckBox("New song")
        self._toggle.setObjectName("import_new_song_toggle")
        self._toggle.toggled.connect(self._on_toggle)
        layout.addWidget(self._toggle)
        self._search = QLineEdit()
        self._search.setObjectName("import_song_search")
        self._search.setPlaceholderText("Search songs...")
        self._search.textChanged.connect(self._on_search)
        layout.addWidget(self._search)
        self._results = QListWidget()
        self._results.setObjectName("import_song_results")
        self._results.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._results.setMinimumHeight(120)
        self._results.currentItemChanged.connect(self._on_pick)
        layout.addWidget(self._results, 1)
        self._hint = QLabel("")
        self._hint.setObjectName("import_song_match_count")
        layout.addWidget(self._hint)

    def _on_toggle(self, _checked: bool) -> None:
        self._apply_mode()
        self._notify()

    def _on_search(self, _text: str) -> None:
        self._show_matches()

    def _on_pick(self, _current, _previous) -> None:
        self._notify()

    def _apply_mode(self) -> None:
        searching = self.is_new_song() is False
        self._search.setVisible(searching)
        self._results.setVisible(searching)
        hint_text = self._hint.text()
        has_hint = hint_text != ""
        show_hint = searching is True and has_hint is True
        self._hint.setVisible(show_hint)

    def _show_matches(self) -> None:
        query = self._search.text()
        needle = query.casefold()
        matched: list[tuple[str, str, str]] = []
        for entry in self._entries:
            label = entry[2]
            folded = label.casefold()
            contains = needle in folded
            if contains is True:
                matched.append(entry)
        self._results.clear()
        shown = 0
        for entry in matched:
            if shown >= _RESULT_LIMIT:
                break
            item = QListWidgetItem(entry[2])
            item.setData(Qt.ItemDataRole.UserRole, entry[0])
            self._results.addItem(item)
            shown = shown + 1
        total = len(matched)
        if total > _RESULT_LIMIT:
            self._hint.setText(f"Showing {shown:,} of {total:,} songs — type to narrow")
        else:
            self._hint.setText("")
        self._apply_mode()

    def _notify(self) -> None:
        if self._on_selection_changed is not None:
            self._on_selection_changed()
