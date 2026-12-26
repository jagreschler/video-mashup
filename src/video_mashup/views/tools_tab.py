from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.views.import_song_template_section import ImportSongTemplateSection


class ToolsTab(QWidget):
    def __init__(
        self, *, db_path: str, on_songs_changed=None, choose_folder=None, metadata_reader=None,
        choose_xml_file=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_songs_changed = on_songs_changed
        self._choose_folder = choose_folder
        self._metadata_reader = metadata_reader
        self._choose_xml_file = choose_xml_file
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        self.setLayout(layout)
        layout.addWidget(QLabel("Scan Audio"))
        row = QHBoxLayout()
        self._folder = QLineEdit()
        self._folder.setObjectName("scan_audio_folder")
        self._folder.setPlaceholderText("Choose a folder of audio files...")
        row.addWidget(self._folder)
        choose = QPushButton("Choose Folder...")
        choose.setObjectName("choose_audio_folder")
        choose.clicked.connect(self._choose)
        row.addWidget(choose)
        layout.addLayout(row)
        scan = QPushButton("Scan Audio")
        scan.setObjectName("scan_audio_button")
        scan.clicked.connect(self._scan)
        layout.addWidget(scan)
        self._status = QLabel("")
        self._status.setObjectName("scan_audio_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._import_section = ImportSongTemplateSection(
            db_path=self._db_path, on_songs_changed=self._on_songs_changed,
            choose_xml_file=self._choose_xml_file,
        )
        layout.addWidget(self._import_section, 1)

    def reload_songs(self) -> None:
        self._import_section.reload_songs()

    def _choose(self) -> None:
        folder = ""
        if self._choose_folder is not None:
            folder = self._choose_folder()
        else:
            folder = QFileDialog.getExistingDirectory(self, "Choose audio folder")
        if folder is None or folder == "":
            return
        self._folder.setText(folder)

    def _scan(self) -> None:
        raw = self._folder.text()
        folder = raw.strip()
        if folder == "":
            self._status.setText("Choose a folder of audio files.")
            return
        folder_path = Path(folder)
        if folder_path.is_dir() is False:
            self._status.setText("Audio folder not found.")
            return
        try:
            scanner = ScanAudio()
            result = scanner.call(
                folder=folder, db_path=self._db_path, metadata_reader=self._metadata_reader,
                progress=self._progress,
            )
        except (RuntimeError, OSError) as error:
            self._status.setText(str(error))
            return
        summary = f"{result.saved} audio file(s), {result.songs_created} song(s) created ({result.matched} matched)"
        if result.skipped > 0:
            summary = f"{summary}, {result.skipped} unchanged skipped"
        self._status.setText(summary)
        if self._on_songs_changed is not None:
            self._on_songs_changed()

    def _progress(self, index: int, total: int, name: str) -> None:
        self._status.setText(f"Scanning audio {index}/{total}: {name}")
        app = QApplication.instance()
        if app is not None:
            app.processEvents()
