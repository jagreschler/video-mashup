import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.views.existing_song_picker import ExistingSongPicker
from video_mashup.views.song_xml_chooser import SongXmlChooser


class ImportSongTemplateSection(QWidget):
    def __init__(self, *, db_path: str, on_songs_changed=None, choose_xml_file=None) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_songs_changed = on_songs_changed
        self._choose_xml_file = choose_xml_file
        self._build()

    def reload_songs(self) -> None:
        self._songs.reload_songs()
        self._song_chosen()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(8)
        self.setLayout(layout)
        layout.addWidget(QLabel("Import Song Template"))
        self._title = self._field(name="import_song_title", placeholder="Song title (e.g. Artist - Song Version 1)")
        self._xml = SongXmlChooser(
            choose_xml_file=self._choose_xml_file, on_error=self._show_error, title_field=self._title,
        )
        layout.addWidget(self._xml)
        self._songs = ExistingSongPicker(db_path=self._db_path)
        combo = self._songs.combo()
        combo.currentIndexChanged.connect(self._song_chosen)
        layout.addWidget(self._songs)
        layout.addWidget(self._title)
        self._artist = self._field(name="import_song_artist", placeholder="Artist (optional)")
        layout.addWidget(self._artist)
        placeholder = "Template name (optional, defaults to song title)"
        self._template_name = self._field(name="import_template_name", placeholder=placeholder)
        layout.addWidget(self._template_name)
        button = QPushButton("Import Song Template")
        button.setObjectName("import_song_button")
        button.clicked.connect(self._import)
        layout.addWidget(button)
        self._status = QLabel("")
        self._status.setObjectName("import_song_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)

    def _field(self, *, name: str, placeholder: str) -> QLineEdit:
        field = QLineEdit()
        field.setObjectName(name)
        field.setPlaceholderText(placeholder)
        return field

    def _show_error(self, message: str) -> None:
        self._status.setText(message)

    def _song_chosen(self, _index: int = 0) -> None:
        song = self._songs.selected_song()
        enabled = song is None
        self._title.setEnabled(enabled)
        self._artist.setEnabled(enabled)
        if song is None:
            return
        self._title.setText(song.name)
        self._artist.setText(song.artist)

    def _import(self) -> None:
        xml_path = self._xml.xml_path()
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
        loaded = self._xml.ensure_loaded(xml_path=xml_path)
        if loaded is False:
            return
        raw_artist = self._artist.text()
        artist = raw_artist.strip()
        raw_template = self._template_name.text()
        template_name = raw_template.strip()
        quiet_track = self._xml.quiet_track()
        song_tracks = self._xml.song_tracks()
        try:
            importer = ImportSongXml()
            saved = importer.call(
                xml_path=xml_path, db_path=self._db_path, speaking_track=quiet_track,
                song_tracks=song_tracks, name=title, artist=artist, template_name=template_name,
            )
        except (RuntimeError, OSError, ValueError, ET.ParseError) as error:
            self._status.setText(str(error))
            return
        cut_count = len(saved.cuts)
        self._status.setText(f"Imported {saved.name} ({cut_count} cuts)")
        if self._on_songs_changed is not None:
            self._on_songs_changed()
