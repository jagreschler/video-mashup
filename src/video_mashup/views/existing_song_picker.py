from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QWidget

from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


class ExistingSongPicker(QWidget):
    def __init__(self, *, db_path: str) -> None:
        super().__init__()
        self._db_path = db_path
        self._build()
        self.reload_songs()

    def reload_songs(self) -> None:
        current = self._combo.currentData()
        combo = self._combo
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("New song...", None)
        library = SongLibrary(path=self._db_path)
        songs = library.list_all()
        selected = 0
        index = 1
        for song in songs:
            label = song.name
            if song.artist != "":
                label = f"{song.artist} - {song.name}"
            combo.addItem(label, song.name)
            if current is not None and song.name == current:
                selected = index
            index = index + 1
        combo.setCurrentIndex(selected)
        combo.blockSignals(False)

    def selected_song_name(self) -> str | None:
        name = self._combo.currentData()
        return name

    def selected_song(self) -> SongCuts | None:
        name = self.selected_song_name()
        if name is None:
            return None
        library = SongLibrary(path=self._db_path)
        song = library.find(name=name)
        return song

    def combo(self) -> QComboBox:
        return self._combo

    def _build(self) -> None:
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._combo = QComboBox()
        self._combo.setObjectName("import_song_picker")
        layout.addWidget(QLabel("Song"))
        layout.addWidget(self._combo)
