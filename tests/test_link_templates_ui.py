import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QLabel, QLineEdit, QListWidget, QPushButton, QTabWidget
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.views.tools_tab import ToolsTab


def test_tools_tab_has_three_subtabs(tmp_path: Path) -> None:
    tab = _tab(db_path=tmp_path / "fingerprints.sqlite3")
    tabs = tab.findChild(QTabWidget, "tools_subtabs")
    assert tabs is not None
    assert tabs.count() == 4
    assert tabs.tabText(0) == "Scan Videos"
    assert tabs.tabText(1) == "Scan Audio"
    assert tabs.tabText(2) == "Import Template"
    assert tabs.tabText(3) == "Link Templates"


def test_selecting_template_fills_suggested_mp3_matches(tmp_path: Path) -> None:
    db_path = _save_linkable_library(folder=tmp_path)
    tab = _tab(db_path=db_path)
    templates = tab.findChild(QListWidget, "link_templates_list")
    matches = tab.findChild(QListWidget, "link_template_audio_matches")
    assert templates is not None
    assert templates.count() == 1
    assert templates.item(0).text() == "Sunset Drive"
    templates.setCurrentRow(0)
    assert matches.count() >= 1
    assert matches.item(0).text() == "Sunset Drive"
    current = tab.findChild(QLabel, "link_template_current")
    assert "2026-12-25-sunset-drive" in current.text()


def test_audio_search_filters_scanned_mp3s(tmp_path: Path) -> None:
    db_path = _save_linkable_library(folder=tmp_path)
    tab = _tab(db_path=db_path)
    templates = tab.findChild(QListWidget, "link_templates_list")
    templates.setCurrentRow(0)
    search = tab.findChild(QLineEdit, "link_template_audio_search")
    search.setText("ocean")
    matches = tab.findChild(QListWidget, "link_template_audio_matches")
    assert matches.count() == 1
    assert matches.item(0).text() == "Ocean Waves"


def test_link_selected_mp3_moves_template_and_notifies(tmp_path: Path) -> None:
    db_path = _save_linkable_library(folder=tmp_path)
    changed = {"count": 0}

    def on_changed() -> None:
        changed["count"] = changed["count"] + 1

    tab = _tab(db_path=db_path, on_songs_changed=on_changed)
    templates = tab.findChild(QListWidget, "link_templates_list")
    templates.setCurrentRow(0)
    matches = tab.findChild(QListWidget, "link_template_audio_matches")
    matches.setCurrentRow(0)
    button = tab.findChild(QPushButton, "link_template_button")
    button.click()
    status = tab.findChild(QLabel, "link_template_status")
    assert "Linked Sunset Drive to Sunset Drive." in status.text()
    store = SongTemplateStore(path=str(db_path))
    moved = store.find(name="Sunset Drive")
    library = SongLibrary(path=str(db_path))
    old_song = library.find(name="2026-12-25-sunset-drive")
    new_id = library.find_id(name="Sunset Drive")
    assert moved is not None
    assert moved.song_id == new_id
    assert old_song is None
    assert changed["count"] >= 1


def _save_linkable_library(*, folder: Path) -> Path:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    video = folder / "2026-12-25-sunset-drive.mp4"
    video.write_bytes(b"video")
    old = SongCuts(
        name="2026-12-25-sunset-drive", source_path=str(video), audio_path=str(video),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=old)
    old_id = library.find_id(name="2026-12-25-sunset-drive")
    audio_path = str(folder / "sunset_drive.mp3")
    ocean_path = str(folder / "ocean.mp3")
    new = SongCuts(
        name="Sunset Drive", source_path="", audio_path=audio_path, duration_seconds=2.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=new)
    new_id = library.find_id(name="Sunset Drive")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=old_id, name="Sunset Drive", source_path=str(video), duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    library.set_template_count(song_id=old_id, count=1)
    audio_library = AudioLibrary(path=str(db_path))
    sunset = AudioFile(
        path=audio_path, name="Sunset Drive", created_at="2026-01-01T00:00:00+00:00", song_id=new_id,
    )
    audio_library.save(audio=sunset)
    ocean = AudioFile(path=ocean_path, name="Ocean Waves", created_at="2026-01-01T00:00:00+00:00")
    audio_library.save(audio=ocean)
    return db_path


def _tab(*, db_path: Path, on_songs_changed=None) -> ToolsTab:
    _app()
    return ToolsTab(db_path=str(db_path), on_songs_changed=on_songs_changed)


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
