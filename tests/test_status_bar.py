import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from short_library_helpers import full_library
from PySide6.QtWidgets import QApplication, QLabel, QProgressBar, QPushButton, QTabWidget
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.value_objects.audio_metadata import AudioMetadata
from video_mashup.views.mashup_window import MashupWindow
from video_mashup.views.status_bar import StatusBar


def test_status_bar_start_update_and_finish() -> None:
    _app()
    bar = StatusBar()
    label = bar.findChild(QLabel, "status_bar_label")
    progress = bar.findChild(QProgressBar, "status_bar_progress")
    assert label.text() == "Ready"
    assert progress.isHidden() is True
    bar.start(label="Working", total=0)
    assert label.text() == "Working"
    assert progress.isHidden() is False
    assert progress.minimum() == 0
    assert progress.maximum() == 0
    bar.start(label="Counting", total=10)
    assert progress.maximum() == 10
    assert progress.value() == 0
    bar.update_progress(done=4, total=10, label="Step 4")
    assert label.text() == "Step 4"
    assert progress.maximum() == 10
    assert progress.value() == 4
    bar.update_progress(done=1, total=0, label="Busy")
    assert progress.maximum() == 0
    bar.finish()
    assert label.text() == "Ready"
    assert progress.isHidden() is True


def test_window_shows_status_bar_and_make_does_not_block(tmp_path: Path) -> None:
    db_path = full_library(tmp_path=tmp_path)
    window = _window(db_path=db_path)
    label = window.findChild(QLabel, "status_bar_label")
    progress = window.findChild(QProgressBar, "status_bar_progress")
    assert label is not None
    assert label.text() == "Ready"
    assert progress is not None
    make = window.findChild(QPushButton, "make")
    make.click()
    assert make.isEnabled() is False
    _wait_enabled(button=make)
    status = window.findChild(QLabel, "status")
    assert status.text().startswith("Made sunset (")
    assert label.text() == "Ready"
    assert progress.isHidden() is True


def test_scan_audio_updates_status_bar_without_blocking(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    audio = folder / "sunset.mp3"
    audio.write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    window = _window(db_path=db_path, choose_folder=lambda: str(folder), metadata_reader=_FixedMetadata())
    tabs = window.findChild(QTabWidget, "workflow_tabs")
    tabs.setCurrentIndex(2)
    choose = window.findChild(QPushButton, "choose_audio_folder")
    choose.click()
    scan = window.findChild(QPushButton, "scan_audio_button")
    scan.click()
    assert scan.isEnabled() is False
    _wait_enabled(button=scan)
    status = window.findChild(QLabel, "scan_audio_status")
    label = window.findChild(QLabel, "status_bar_label")
    assert "1 audio file(s), 1 song(s) created" in status.text()
    assert label.text() == "Ready"


class _FixedMetadata:
    def call(self, *, path: str) -> AudioMetadata:
        return AudioMetadata(title="Sunset Drive", artist="The Horizon", duration_seconds=8.0)


def _window(*, db_path: Path, choose_folder=None, metadata_reader=None) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
        choose_folder=choose_folder, metadata_reader=metadata_reader,
    )


def _wait_enabled(*, button: QPushButton) -> None:
    app = _app()
    steps = 0
    while button.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1
    assert button.isEnabled() is True


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
