from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout, QWidget,
)

from video_mashup.commands.scan_audio import ScanAudio
from video_mashup.queries.find_scanned_audio_folders import FindScannedAudioFolders
from video_mashup.views.background_task_runner import BackgroundTaskRunner
from video_mashup.views.section_splitter import SectionSplitter
from video_mashup.views.status_bar import StatusBar
from video_mashup.views.titled_section import TitledSection


class ScanAudioSection(QWidget):
    def __init__(
        self, *, db_path: str, on_songs_changed=None, choose_folder=None, metadata_reader=None,
        status_bar: StatusBar | None = None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_songs_changed = on_songs_changed
        self._choose_folder = choose_folder
        self._metadata_reader = metadata_reader
        self._status_bar = status_bar
        self._report = None
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(4)
        self.setLayout(layout)
        folder_section = TitledSection(title="Audio folder")
        row = QHBoxLayout()
        self._folder = QLineEdit()
        self._folder.setObjectName("scan_audio_folder")
        self._folder.setPlaceholderText("Choose a folder of audio files...")
        row.addWidget(self._folder)
        choose = QPushButton("Choose Folder...")
        choose.setObjectName("choose_audio_folder")
        choose.clicked.connect(self._choose)
        row.addWidget(choose)
        folder_section.add_row(row=row)
        self._folders = QListWidget()
        self._folders.setObjectName("scanned_audio_folders_list")
        folders_section = TitledSection(title="Scanned folders")
        folders_section.add(widget=self._folders, stretch=1)
        splitter = SectionSplitter(object_name="scan_audio_sections")
        splitter.add(widget=folder_section)
        splitter.add(widget=folders_section, stretch=1)
        layout.addWidget(splitter, 1)
        self._scan_button = QPushButton("Scan Audio")
        self._scan_button.setObjectName("scan_audio_button")
        self._scan_button.clicked.connect(self._scan)
        layout.addWidget(self._scan_button)
        self._status = QLabel("")
        self._status.setObjectName("scan_audio_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._runner = BackgroundTaskRunner(parent=self)
        self._runner.progressed.connect(self._on_progress)
        self._runner.succeeded.connect(self._scan_done)
        self._runner.failed.connect(self._scan_failed)
        self._refresh_folders()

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
        if self._runner.is_running() is True:
            return
        self._scan_folder = folder
        self._scan_button.setEnabled(False)
        if self._status_bar is not None:
            self._status_bar.start(label="Scanning audio...")
        self._runner.start(work=self._scan_work)

    def _scan_work(self, report):
        self._report = report
        scanner = ScanAudio()
        result = scanner.call(
            folder=self._scan_folder, db_path=self._db_path, metadata_reader=self._metadata_reader,
            progress=self._scan_progress,
        )
        return result

    def _scan_progress(self, index: int, total: int, name: str) -> None:
        report = self._report
        if report is None:
            return
        label = f"Scanning audio ({index}/{total}): {name}"
        report(index, total, label)

    def _on_progress(self, done: int, total: int, label: str) -> None:
        if self._status_bar is None:
            return
        self._status_bar.update_progress(done=done, total=total, label=label)

    def _scan_done(self, result) -> None:
        summary = f"{result.saved} audio file(s), {result.songs_created} song(s) created ({result.matched} matched)"
        if result.skipped > 0:
            summary = f"{summary}, {result.skipped} unchanged skipped"
        self._status.setText(summary)
        self._scan_button.setEnabled(True)
        self._refresh_folders()
        if self._status_bar is not None:
            self._status_bar.finish()
        if self._on_songs_changed is not None:
            self._on_songs_changed()

    def _scan_failed(self, error) -> None:
        self._status.setText(str(error))
        self._scan_button.setEnabled(True)
        if self._status_bar is not None:
            self._status_bar.finish()

    def _refresh_folders(self) -> None:
        finder = FindScannedAudioFolders()
        folders = finder.call(db_path=self._db_path)
        self._folders.clear()
        for folder in folders:
            label = self._folder_label(folder_path=folder.folder_path, entry_count=folder.entry_count)
            self._folders.addItem(label)

    def _folder_label(self, *, folder_path: str, entry_count: int) -> str:
        noun = "entries"
        if entry_count == 1:
            noun = "entry"
        return f"{folder_path} ({entry_count} {noun})"
