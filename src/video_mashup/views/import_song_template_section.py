import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.queries.list_song_xml_tracks import ListSongXmlTracks
from video_mashup.value_objects.song_xml_track import SongXmlTrack


class ImportSongTemplateSection(QWidget):
    def __init__(self, *, db_path: str, on_songs_changed=None, choose_xml_file=None) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_songs_changed = on_songs_changed
        self._choose_xml_file = choose_xml_file
        self._song_tracks: tuple[int, ...] = (1, 2)
        self._loaded_path = ""
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(8)
        self.setLayout(layout)
        layout.addWidget(QLabel("Import Song Template"))
        row = QHBoxLayout()
        self._path = QLineEdit()
        self._path.setObjectName("song_xml_path")
        self._path.setPlaceholderText("Choose a Filmora XML file...")
        row.addWidget(self._path)
        choose = QPushButton("Choose XML...")
        choose.setObjectName("choose_song_xml")
        choose.clicked.connect(self._choose)
        row.addWidget(choose)
        layout.addLayout(row)
        quiet_row = QHBoxLayout()
        quiet_row.addWidget(QLabel("Quiet track"))
        self._quiet = QComboBox()
        self._quiet.setObjectName("quiet_track")
        self._quiet.addItem("None", None)
        quiet_row.addWidget(self._quiet)
        layout.addLayout(quiet_row)
        self._title = QLineEdit()
        self._title.setObjectName("import_song_title")
        self._title.setPlaceholderText("Song title (e.g. Artist - Song Version 1)")
        layout.addWidget(self._title)
        self._artist = QLineEdit()
        self._artist.setObjectName("import_song_artist")
        self._artist.setPlaceholderText("Artist (optional)")
        layout.addWidget(self._artist)
        button = QPushButton("Import Song Template")
        button.setObjectName("import_song_button")
        button.clicked.connect(self._import)
        layout.addWidget(button)
        self._status = QLabel("")
        self._status.setObjectName("import_song_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

    def _choose(self) -> None:
        path = ""
        if self._choose_xml_file is not None:
            path = self._choose_xml_file()
        else:
            chosen = QFileDialog.getOpenFileName(self, "Choose Filmora XML", "", "XML files (*.xml)")
            path = chosen[0]
        if path is None or path == "":
            return
        self._path.setText(path)
        self._load_tracks(path=path)

    def _load_tracks(self, *, path: str) -> bool:
        try:
            lister = ListSongXmlTracks()
            tracks = lister.call(xml_path=path)
        except (OSError, ValueError, ET.ParseError) as error:
            self._status.setText(str(error))
            self._reset_quiet()
            self._loaded_path = ""
            return False
        self._fill_quiet(tracks=tracks)
        numbers = []
        for track in tracks:
            numbers.append(track.number)
        self._song_tracks = tuple(numbers)
        self._loaded_path = path
        title = self._title.text()
        if title == "":
            xml_file = Path(path)
            self._title.setText(xml_file.stem)
        return True

    def _reset_quiet(self) -> None:
        self._quiet.clear()
        self._quiet.addItem("None", None)

    def _fill_quiet(self, *, tracks: tuple[SongXmlTrack, ...]) -> None:
        self._reset_quiet()
        for track in tracks:
            count_label = f"{track.clip_count} clips"
            if track.clip_count == 1:
                count_label = "1 clip"
            label = f"Track {track.number}: {count_label}"
            self._quiet.addItem(label, track.number)

    def _import(self) -> None:
        raw_path = self._path.text()
        xml_path = raw_path.strip()
        raw_title = self._title.text()
        title = raw_title.strip()
        if xml_path == "":
            self._status.setText("Choose a Filmora XML file.")
            return
        xml_file = Path(xml_path)
        if xml_file.is_file() is False:
            self._status.setText("Song XML file not found.")
            return
        if title == "":
            self._status.setText("Enter a song title.")
            return
        if xml_path != self._loaded_path:
            loaded = self._load_tracks(path=xml_path)
            if loaded is False:
                return
        raw_artist = self._artist.text()
        artist = raw_artist.strip()
        quiet_track = self._quiet.currentData()
        try:
            importer = ImportSongXml()
            saved = importer.call(
                xml_path=xml_path, db_path=self._db_path, speaking_track=quiet_track,
                song_tracks=self._song_tracks, name=title, artist=artist,
            )
        except (RuntimeError, OSError, ValueError, ET.ParseError) as error:
            self._status.setText(str(error))
            return
        cut_count = len(saved.cuts)
        self._status.setText(f"Imported {saved.name} ({cut_count} cuts)")
        if self._on_songs_changed is not None:
            self._on_songs_changed()
