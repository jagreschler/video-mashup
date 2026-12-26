import xml.etree.ElementTree as ET
from pathlib import Path

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from video_mashup.queries.find_video_linked_audio import FindVideoLinkedAudio
from video_mashup.queries.list_song_xml_tracks import ListSongXmlTracks
from video_mashup.queries.read_song_xml_sequence import ReadSongXmlSequence
from video_mashup.value_objects.song_xml_track import SongXmlTrack


class SongXmlChooser(QWidget):
    def __init__(
        self, *, choose_xml_file=None, on_error=None, on_loaded=None, title_field: QLineEdit | None = None,
    ) -> None:
        super().__init__()
        self._choose_xml_file = choose_xml_file
        self._on_error = on_error
        self._on_loaded = on_loaded
        self._title_field = title_field
        self._song_tracks: tuple[int, ...] = (1, 2)
        self._loaded_path = ""
        self._build()

    def xml_path(self) -> str:
        raw = self._path.text()
        path = raw.strip()
        return path

    def quiet_track(self) -> int | None:
        track = self._quiet.currentData()
        return track

    def song_tracks(self) -> tuple[int, ...]:
        return self._song_tracks

    def ensure_loaded(self, *, xml_path: str) -> bool:
        if xml_path == self._loaded_path:
            return True
        loaded = self._load_tracks(path=xml_path)
        return loaded

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.setLayout(layout)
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
            if self._on_error is not None:
                self._on_error(str(error))
            self._fill_quiet(tracks=())
            self._loaded_path = ""
            return False
        self._fill_quiet(tracks=tracks)
        numbers = []
        for track in tracks:
            numbers.append(track.number)
        self._song_tracks = tuple(numbers)
        self._loaded_path = path
        if self._title_field is not None:
            title = self._title_field.text()
            if title == "":
                xml_file = Path(path)
                self._title_field.setText(xml_file.stem)
        self._report_video(path=path)
        return True

    def _report_video(self, *, path: str) -> None:
        if self._on_loaded is None:
            return
        reader = ReadSongXmlSequence()
        sequence = reader.call(xml_path=path)
        finder = FindVideoLinkedAudio()
        ignored = finder.call(sequence=sequence)
        self._on_loaded(ignored.video_clip_count)

    def _fill_quiet(self, *, tracks: tuple[SongXmlTrack, ...]) -> None:
        self._quiet.clear()
        self._quiet.addItem("None", None)
        for track in tracks:
            count_label = f"{track.clip_count} clips"
            if track.clip_count == 1:
                count_label = "1 clip"
            label = f"Track {track.number}: {count_label}"
            self._quiet.addItem(label, track.number)
