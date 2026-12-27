import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QCheckBox, QListWidget, QPushButton
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.views.tools_tab import ToolsTab


def test_link_same_song_mp3_updates_audio_path_and_hides_template(tmp_path: Path) -> None:
    db_path, song_id, audio_path = _same_song_mp4_and_mp3(folder=tmp_path)
    tab = _tab(db_path=db_path)
    templates = tab.findChild(QListWidget, "link_templates_list")
    checkbox = tab.findChild(QCheckBox, "show_linked_templates_checkbox")
    assert checkbox is not None
    assert checkbox.isChecked() is False
    assert templates.count() == 1
    templates.setCurrentRow(0)
    matches = tab.findChild(QListWidget, "link_template_audio_matches")
    matches.setCurrentRow(0)
    button = tab.findChild(QPushButton, "link_template_button")
    button.click()
    library = SongLibrary(path=str(db_path))
    song = library.find_by_id(song_id=song_id)
    assert song is not None
    assert song.audio_path == audio_path
    assert templates.count() == 0


def _same_song_mp4_and_mp3(*, folder: Path) -> tuple[Path, int, str]:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    video = folder / "clip_a.mp4"
    video.write_bytes(b"video")
    song = SongCuts(
        name="Sunset Drive", source_path=str(video), audio_path=str(video),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=song)
    song_id = library.find_id(name="Sunset Drive")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=song_id, name="Sunset Drive", source_path=str(video), duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    library.set_template_count(song_id=song_id, count=1)
    audio_path = str(folder / "sunset.mp3")
    audio_library = AudioLibrary(path=str(db_path))
    audio = AudioFile(
        path=audio_path, name="Sunset Drive", created_at="2026-01-01T00:00:00+00:00", song_id=song_id,
    )
    audio_library.save(audio=audio)
    return db_path, song_id, audio_path


def _tab(*, db_path: Path) -> ToolsTab:
    _app()
    return ToolsTab(db_path=str(db_path))


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
