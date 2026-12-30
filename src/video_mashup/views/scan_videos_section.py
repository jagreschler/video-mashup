from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from video_mashup.commands.scan_videos import ScanVideos
from video_mashup.views.background_task_runner import BackgroundTaskRunner
from video_mashup.views.section_splitter import SectionSplitter
from video_mashup.views.status_bar import StatusBar
from video_mashup.views.titled_section import TitledSection


class ScanVideosSection(QWidget):
    def __init__(
        self, *, db_path: str, on_videos_changed=None, choose_folder=None, status_bar: StatusBar | None = None,
        scan_videos_command=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_videos_changed = on_videos_changed
        self._choose_folder = choose_folder
        self._status_bar = status_bar
        self._scan_videos_command = scan_videos_command
        self._report = None
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(4)
        self.setLayout(layout)
        folder_section = TitledSection(title="Video folder")
        row = QHBoxLayout()
        self._folder = QLineEdit()
        self._folder.setObjectName("scan_videos_folder")
        self._folder.setPlaceholderText("Choose a folder of video files...")
        row.addWidget(self._folder)
        choose = QPushButton("Choose Folder...")
        choose.setObjectName("choose_videos_folder")
        choose.clicked.connect(self._choose)
        row.addWidget(choose)
        folder_section.add_row(row=row)
        group_label = QLabel("Group (optional)")
        group_label.setObjectName("scan_videos_group_label")
        folder_section.add(widget=group_label)
        self._group = QLineEdit()
        self._group.setObjectName("scan_videos_group")
        self._group.setPlaceholderText("Optional group name...")
        folder_section.add(widget=self._group)
        splitter = SectionSplitter(object_name="scan_videos_sections")
        splitter.add(widget=folder_section, stretch=1)
        layout.addWidget(splitter, 1)
        self._scan_button = QPushButton("Scan Videos")
        self._scan_button.setObjectName("scan_videos_button")
        self._scan_button.clicked.connect(self._scan)
        layout.addWidget(self._scan_button)
        self._status = QLabel("")
        self._status.setObjectName("scan_videos_status")
        self._status.setWordWrap(True)
        layout.addWidget(self._status)
        self._runner = BackgroundTaskRunner(parent=self)
        self._runner.progressed.connect(self._on_progress)
        self._runner.succeeded.connect(self._scan_done)
        self._runner.failed.connect(self._scan_failed)

    def _choose(self) -> None:
        folder = ""
        if self._choose_folder is not None:
            folder = self._choose_folder()
        else:
            folder = QFileDialog.getExistingDirectory(self, "Choose video folder")
        if folder is None or folder == "":
            return
        self._folder.setText(folder)

    def _scan(self) -> None:
        raw = self._folder.text()
        folder = raw.strip()
        if folder == "":
            self._status.setText("Choose a folder of video files.")
            return
        folder_path = Path(folder)
        if folder_path.is_dir() is False:
            self._status.setText("Video folder not found.")
            return
        if self._runner.is_running() is True:
            return
        group_raw = self._group.text()
        group = group_raw.strip()
        self._scan_folder = folder
        self._scan_group = None
        if group != "":
            self._scan_group = group
        self._scan_button.setEnabled(False)
        if self._status_bar is not None:
            self._status_bar.start(label="Scanning videos...")
        self._runner.start(work=self._scan_work)

    def _scan_work(self, report):
        self._report = report
        scan_videos_command = self._scan_videos_command
        if scan_videos_command is None:
            scan_videos_command = ScanVideos()
        result = scan_videos_command.call(
            folder=self._scan_folder, sample_fps=1.0, db_path=self._db_path,
            group=self._scan_group, progress=self._scan_progress,
        )
        return result

    def _scan_progress(self, index: int, total: int, name: str) -> None:
        report = self._report
        if report is None:
            return
        label = f"Scanning videos ({index}/{total}): {name}"
        report(index, total, label)

    def _on_progress(self, done: int, total: int, label: str) -> None:
        if self._status_bar is None:
            return
        self._status_bar.update_progress(done=done, total=total, label=label)

    def _scan_done(self, result) -> None:
        summary = (
            f"Scanned {result.scanned} video(s), {result.cached} cached, "
            f"{result.copied} duplicate(s), {result.frames_stored} frame(s) stored."
        )
        self._status.setText(summary)
        self._scan_button.setEnabled(True)
        if self._status_bar is not None:
            self._status_bar.finish()
        if self._on_videos_changed is not None:
            self._on_videos_changed()

    def _scan_failed(self, error) -> None:
        self._status.setText(str(error))
        self._scan_button.setEnabled(True)
        if self._status_bar is not None:
            self._status_bar.finish()
