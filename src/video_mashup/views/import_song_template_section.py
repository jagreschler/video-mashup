import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.views.existing_song_picker import ExistingSongPicker
from video_mashup.views.song_xml_chooser import SongXmlChooser
from video_mashup.views.titled_section import TitledSection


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
        self._layout = layout
        self.setLayout(layout)
        self._title = self._field(name="import_song_title", placeholder="Song title (e.g. Artist - Song Version 1)")
        self._xml = SongXmlChooser(
            choose_xml_file=self._choose_xml_file, on_error=self._show_error,
            on_loaded=self._xml_loaded, title_field=self._title,
        )
        xml_section = TitledSection(title="XML file")
        xml_section.add(widget=self._xml)
        layout.addWidget(xml_section)
        self._songs = ExistingSongPicker(db_path=self._db_path, on_selection_changed=self._song_chosen)
        self._artist = self._field(name="import_song_artist", placeholder="Artist (optional)")
        self._song_section = TitledSection(title="Song")
        self._song_section.add(widget=self._songs, stretch=1)
        self._song_section.add(widget=self._title)
        self._song_section.add(widget=self._artist)
        layout.addWidget(self._song_section, 1)
        placeholder = "Template name (optional, defaults to song title)"
        self._template_name = self._field(name="import_template_name", placeholder=placeholder)
        template_section = TitledSection(title="Template")
        template_section.add(widget=self._template_name)
        layout.addWidget(template_section)
        button = QPushButton("Import Song Template")
        button.setObjectName("import_song_button")
        button.clicked.connect(self._import)
        layout.addWidget(button)
        self._status = QLabel("")
        self._status.setObjectName("import_song_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        layout.addStretch(0)
        self._bottom_stretch = layout.count() - 1
        self._song_chosen()

    def _field(self, *, name: str, placeholder: str) -> QLineEdit:
        field = QLineEdit()
        field.setObjectName(name)
        field.setPlaceholderText(placeholder)
        return field

    def _show_error(self, message: str) -> None:
        self._status.setText(message)

    def _xml_loaded(self, video_clip_count: int) -> None:
        if video_clip_count > 0:
            warning = (
                f"Warning: XML contains {video_clip_count} video clip(s); "
                "video and its audio will be ignored."
            )
            self._status.setText(warning)
            return
        self._status.setText("")

    def _song_chosen(self) -> None:
        new_song = self._songs.is_new_song()
        self._title.setVisible(new_song)
        self._artist.setVisible(new_song)
        if new_song is True:
            self._layout.setStretchFactor(self._song_section, 0)
            self._layout.setStretch(self._bottom_stretch, 1)
            return
        self._layout.setStretchFactor(self._song_section, 1)
        self._layout.setStretch(self._bottom_stretch, 0)

    def _import(self) -> None:
        xml_path = self._xml.xml_path()
        if xml_path == "":
            self._status.setText("Choose a Filmora XML file.")
            return
        xml_file = Path(xml_path)
        if xml_file.is_file() is False:
            self._status.setText("Song XML file not found.")
            return
        title, artist = self._import_song()
        if title is None:
            return
        loaded = self._xml.ensure_loaded(xml_path=xml_path)
        if loaded is False:
            return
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
        message = f"Imported {saved.name} ({cut_count} cuts)"
        if saved.ignored_video_clips > 0:
            message = f"{message} — warning: ignored {saved.ignored_video_clips} video clip(s)"
        self._status.setText(message)
        if self._on_songs_changed is not None:
            self._on_songs_changed()

    def _import_song(self) -> tuple[str | None, str]:
        if self._songs.is_new_song() is False:
            song = self._songs.selected_song()
            if song is None:
                self._status.setText("Select a song or check New song.")
                return None, ""
            return song.name, song.artist
        raw_title = self._title.text()
        title = raw_title.strip()
        if title == "":
            self._status.setText("Enter a song title.")
            return None, ""
        raw_artist = self._artist.text()
        artist = raw_artist.strip()
        return title, artist
