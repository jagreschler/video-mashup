import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QCheckBox, QLabel, QListWidget, QPushButton
from video_mashup.queries.find_linkable_song_templates import FindLinkableSongTemplates
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.views.tools_tab import ToolsTab


def test_default_list_hides_templates_already_linked_to_mp3(tmp_path: Path) -> None:
    db_path = _save_mixed_templates(folder=tmp_path)
    finder = FindLinkableSongTemplates()
    unlinked = finder.call(db_path=str(db_path), include_linked=False)
    linked = finder.call(db_path=str(db_path), include_linked=True)
    unlinked_names = []
    for template in unlinked:
        unlinked_names.append(template.name)
    assert unlinked_names == ["Sunset Drive"]
    assert len(linked) == 2
    tab = _tab(db_path=db_path)
    templates = tab.findChild(QListWidget, "link_templates_list")
    checkbox = tab.findChild(QCheckBox, "show_linked_templates_checkbox")
    assert checkbox is not None
    assert checkbox.isChecked() is False
    assert templates.count() == 1
    assert templates.item(0).text() == "Sunset Drive"


def test_linking_hides_template_from_default_list(tmp_path: Path) -> None:
    db_path = _save_linkable_library(folder=tmp_path)
    tab = _tab(db_path=db_path)
    templates = tab.findChild(QListWidget, "link_templates_list")
    templates.setCurrentRow(0)
    matches = tab.findChild(QListWidget, "link_template_audio_matches")
    matches.setCurrentRow(0)
    button = tab.findChild(QPushButton, "link_template_button")
    button.click()
    status = tab.findChild(QLabel, "link_template_status")
    assert "Linked Sunset Drive to Sunset Drive." in status.text()
    assert templates.count() == 0


def test_show_already_linked_reveals_templates_for_rename_or_delete(tmp_path: Path) -> None:
    db_path = _save_mixed_templates(folder=tmp_path)
    tab = _tab(db_path=db_path)
    templates = tab.findChild(QListWidget, "link_templates_list")
    checkbox = tab.findChild(QCheckBox, "show_linked_templates_checkbox")
    assert templates.count() == 1
    checkbox.setChecked(True)
    names = []
    index = 0
    while index < templates.count():
        names.append(templates.item(index).text())
        index = index + 1
    assert "Ocean Waves" in names
    assert "Sunset Drive" in names
    ocean_row = names.index("Ocean Waves")
    templates.setCurrentRow(ocean_row)
    rename = tab.findChild(QPushButton, "rename_template_button")
    delete = tab.findChild(QPushButton, "delete_template_button")
    assert rename is not None
    assert delete is not None
    assert templates.currentItem().text() == "Ocean Waves"


def _save_mixed_templates(*, folder: Path) -> Path:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    video = folder / "sunset.mp4"
    video.write_bytes(b"video")
    unlinked = SongCuts(
        name="sunset", source_path=str(video), audio_path=str(video),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=unlinked)
    unlinked_id = library.find_id(name="sunset")
    audio_path = str(folder / "ocean.mp3")
    linked = SongCuts(
        name="Ocean Waves", source_path="", audio_path=audio_path, duration_seconds=2.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=linked)
    linked_id = library.find_id(name="Ocean Waves")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    store.save(
        song_id=unlinked_id, name="Sunset Drive", source_path=str(video), duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    store.save(
        song_id=linked_id, name="Ocean Waves", source_path="ocean.xml", duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    library.set_template_count(song_id=unlinked_id, count=1)
    library.set_template_count(song_id=linked_id, count=1)
    return db_path


def _save_linkable_library(*, folder: Path) -> Path:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    video = folder / "sunset.mp4"
    video.write_bytes(b"video")
    old = SongCuts(
        name="sunset", source_path=str(video), audio_path=str(video),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=old)
    old_id = library.find_id(name="sunset")
    audio_path = str(folder / "sunset.mp3")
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
    return db_path


def _tab(*, db_path: Path) -> ToolsTab:
    _app()
    return ToolsTab(db_path=str(db_path))


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
