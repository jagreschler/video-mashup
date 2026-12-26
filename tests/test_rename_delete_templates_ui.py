import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QLabel, QListWidget, QPushButton
from video_mashup.commands.rename_song_template import RenameSongTemplate
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.views.tools_tab import ToolsTab


def test_rename_song_template_renames_and_rejects_empty_or_duplicate(tmp_path: Path) -> None:
    db_path = _save_templates(folder=tmp_path, names=("Sunset Drive", "Ocean Waves"))
    rename_song_template_command = RenameSongTemplate()
    rename_song_template_command.call(
        db_path=str(db_path), old_name="Sunset Drive", new_name="  Mountain Trail  ",
    )
    store = SongTemplateStore(path=str(db_path))
    renamed = store.find(name="Mountain Trail")
    assert renamed is not None
    assert store.find(name="Sunset Drive") is None
    empty_error = _rename_error(db_path=db_path, old_name="Mountain Trail", new_name="   ")
    assert empty_error == "Template name cannot be empty."
    duplicate_error = _rename_error(db_path=db_path, old_name="Mountain Trail", new_name="Ocean Waves")
    assert duplicate_error == "Song template already exists: Ocean Waves"


def test_rename_button_renames_template_and_notifies(tmp_path: Path) -> None:
    db_path = _save_templates(folder=tmp_path, names=("Sunset Drive",))
    changed = {"count": 0}

    def on_changed() -> None:
        changed["count"] = changed["count"] + 1

    def prompt_rename(current_name: str) -> str | None:
        assert current_name == "Sunset Drive"
        return "Ocean Waves"

    tab = _tab(db_path=db_path, on_songs_changed=on_changed, prompt_rename=prompt_rename)
    templates = tab.findChild(QListWidget, "link_templates_list")
    templates.setCurrentRow(0)
    button = tab.findChild(QPushButton, "rename_template_button")
    button.click()
    store = SongTemplateStore(path=str(db_path))
    renamed = store.find(name="Ocean Waves")
    status = tab.findChild(QLabel, "link_template_status")
    assert renamed is not None
    assert store.find(name="Sunset Drive") is None
    assert templates.currentItem().text() == "Ocean Waves"
    assert "Renamed Sunset Drive to Ocean Waves." in status.text()
    assert changed["count"] >= 1


def test_delete_button_deletes_template_and_updates_count(tmp_path: Path) -> None:
    db_path = _save_templates(folder=tmp_path, names=("Sunset Drive",))
    changed = {"count": 0}

    def on_changed() -> None:
        changed["count"] = changed["count"] + 1

    def confirm_delete(template_name: str) -> bool:
        assert template_name == "Sunset Drive"
        return True

    tab = _tab(db_path=db_path, on_songs_changed=on_changed, confirm_delete=confirm_delete)
    templates = tab.findChild(QListWidget, "link_templates_list")
    templates.setCurrentRow(0)
    button = tab.findChild(QPushButton, "delete_template_button")
    button.click()
    store = SongTemplateStore(path=str(db_path))
    library = SongLibrary(path=str(db_path))
    song = library.find(name="Sunset Drive")
    status = tab.findChild(QLabel, "link_template_status")
    assert store.find(name="Sunset Drive") is None
    assert song is not None
    assert song.song_template_count == 0
    assert templates.count() == 0
    assert "Deleted Sunset Drive." in status.text()
    assert changed["count"] >= 1


def test_cancel_delete_leaves_template_untouched(tmp_path: Path) -> None:
    db_path = _save_templates(folder=tmp_path, names=("Sunset Drive",))

    def confirm_delete(template_name: str) -> bool:
        return False

    tab = _tab(db_path=db_path, confirm_delete=confirm_delete)
    templates = tab.findChild(QListWidget, "link_templates_list")
    templates.setCurrentRow(0)
    button = tab.findChild(QPushButton, "delete_template_button")
    button.click()
    store = SongTemplateStore(path=str(db_path))
    kept = store.find(name="Sunset Drive")
    assert kept is not None
    assert templates.count() == 1


def _rename_error(*, db_path: Path, old_name: str, new_name: str) -> str:
    rename_song_template_command = RenameSongTemplate()
    try:
        rename_song_template_command.call(db_path=str(db_path), old_name=old_name, new_name=new_name)
    except ValueError as error:
        return str(error)
    return ""


def _save_templates(*, folder: Path, names: tuple[str, ...]) -> Path:
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="Sunset Drive", source_path="", audio_path=str(folder / "sunset.mp3"),
        duration_seconds=2.0, cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=song)
    song_id = library.find_id(name="Sunset Drive")
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=False),)
    for name in names:
        store.save(
            song_id=song_id, name=name, source_path="sunset.xml", duration_seconds=2.0,
            created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
        )
    library.set_template_count(song_id=song_id, count=len(names))
    return db_path


def _tab(*, db_path: Path, on_songs_changed=None, prompt_rename=None, confirm_delete=None) -> ToolsTab:
    _app()
    return ToolsTab(
        db_path=str(db_path), on_songs_changed=on_songs_changed,
        prompt_rename=prompt_rename, confirm_delete=confirm_delete,
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
