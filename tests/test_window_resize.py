import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QListWidget, QTabWidget, QTableWidget
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.views.mashup_window import MashupWindow


def test_window_opens_at_520_and_can_resize_wider(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    assert window.minimumWidth() == 520
    assert window.width() == 520
    window.resize(900, window.height())
    assert window.width() == 900
    assert window.minimumWidth() == 520


def test_song_lists_grow_when_window_is_taller(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive", artist="The Horizon")
    _save_song(db_path=db_path, name="Ocean Waves", artist="Blue Harbor")
    window = _window(db_path=db_path)
    app = _app()
    window.show()
    window.resize(700, window.height())
    app.processEvents()
    table = window.findChild(QTableWidget, "song_table")
    results = window.findChild(QListWidget, "import_song_results")
    start_table = table.height()
    assert results.height() >= 120
    window.resize(700, 1400)
    app.processEvents()
    assert table.height() > start_table
    assert table.height() > 300
    tabs = window.findChild(QTabWidget, "workflow_tabs")
    tabs.setCurrentIndex(2)
    app.processEvents()
    assert results.height() > 300


def _save_song(*, db_path: Path, name: str, artist: str) -> None:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist=artist,
    )
    library.save(song=song)


def _window(*, db_path: Path) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
