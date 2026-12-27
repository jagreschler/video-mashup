import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import (
    QApplication, QLabel, QLineEdit, QListWidget, QPushButton, QTabWidget, QTableWidget,
)
from video_mashup import __version__
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_metadata import AudioMetadata
from video_mashup.views.mashup_window import MashupWindow


def test_window_has_three_workflow_tabs(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    title = window.windowTitle()
    expected = f"Video Mash-up (v{__version__})"
    assert title == expected
    tabs = window.findChild(QTabWidget, "workflow_tabs")
    assert tabs is not None
    assert tabs.count() == 3
    assert tabs.tabText(0) == "Music Video"
    assert tabs.tabText(1) == "Seamless Video"
    assert tabs.tabText(2) == "Tools"


def test_scan_audio_creates_song_and_refreshes_music_video_list(tmp_path: Path) -> None:
    folder = tmp_path / "music"
    folder.mkdir()
    audio = folder / "sunset.mp3"
    audio.write_bytes(b"ID3")
    db_path = tmp_path / "fingerprints.sqlite3"
    window = _window(
        db_path=db_path, choose_folder=lambda: str(folder), metadata_reader=_FixedMetadata(),
    )
    table = window.findChild(QTableWidget, "song_table")
    assert table.rowCount() == 0
    choose = window.findChild(QPushButton, "choose_audio_folder")
    choose.click()
    folder_input = window.findChild(QLineEdit, "scan_audio_folder")
    assert folder_input.text() == str(folder)
    scan = window.findChild(QPushButton, "scan_audio_button")
    scan.click()
    app = QApplication.instance()
    steps = 0
    while scan.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1
    status = window.findChild(QLabel, "scan_audio_status")
    assert "1 audio file(s), 1 song(s) created" in status.text()
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="Sunset Drive")
    assert stored is not None
    assert stored.artist == "The Horizon"
    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "Sunset Drive"
    results = window.findChild(QListWidget, "import_song_results")
    assert results.count() == 1
    assert results.item(0).text() == "The Horizon - Sunset Drive"


def test_scan_audio_reports_empty_or_missing_folder(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    scan = window.findChild(QPushButton, "scan_audio_button")
    status = window.findChild(QLabel, "scan_audio_status")
    scan.click()
    assert status.text() != ""
    folder_input = window.findChild(QLineEdit, "scan_audio_folder")
    missing = tmp_path / "missing-audio"
    folder_input.setText(str(missing))
    scan.click()
    assert "folder" in status.text().lower()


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


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
