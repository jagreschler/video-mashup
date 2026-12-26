import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLineEdit, QTableWidget
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.value_objects.song_segment import SongSegment
from video_mashup.views.song_picker import SongPicker


def test_list_linked_song_names_returns_only_templated_songs(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive")
    _save_song(db_path=db_path, name="Ocean Waves")
    _save_template(db_path=db_path, song_name="Sunset Drive")
    store = SongTemplateStore(path=str(db_path))
    names = store.list_linked_song_names()
    assert names == frozenset({"Sunset Drive"})
    missing = SongTemplateStore(path=str(tmp_path / "missing.sqlite3"))
    empty = missing.list_linked_song_names()
    assert empty == frozenset()


def test_load_ui_choices_marks_templated_song_groups(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive")
    _save_song(db_path=db_path, name="Ocean Waves")
    _save_template(db_path=db_path, song_name="Sunset Drive")
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    marked = _group_flags(groups=choices.song_groups)
    assert marked["Sunset Drive"] is True
    assert marked["Ocean Waves"] is False


def test_song_picker_highlights_templated_rows_after_search() -> None:
    picker = _picker()
    table = picker.findChild(QTableWidget, "song_table")
    sunset_title = table.item(1, 0)
    sunset_length = table.item(1, 1)
    ocean_title = table.item(0, 0)
    ocean_length = table.item(0, 1)
    assert sunset_title.text() == "Sunset Drive"
    assert ocean_title.text() == "Ocean Waves"
    _assert_templated(item=sunset_title)
    _assert_templated(item=sunset_length)
    _assert_plain(item=ocean_title)
    _assert_plain(item=ocean_length)
    search = picker.findChild(QLineEdit, "song_search")
    search.setText("Sunset")
    assert table.rowCount() == 1
    filtered_title = table.item(0, 0)
    filtered_length = table.item(0, 1)
    assert filtered_title.text() == "Sunset Drive"
    _assert_templated(item=filtered_title)
    _assert_templated(item=filtered_length)
    search.setText("Ocean")
    assert table.rowCount() == 1
    plain_title = table.item(0, 0)
    plain_length = table.item(0, 1)
    assert plain_title.text() == "Ocean Waves"
    _assert_plain(item=plain_title)
    _assert_plain(item=plain_length)


def _assert_templated(*, item) -> None:
    background = item.background()
    foreground = item.foreground()
    background_color = background.color()
    foreground_color = foreground.color()
    assert background_color.name() == "#e6f4ea"
    assert foreground_color.name() == "#133a1b"


def _assert_plain(*, item) -> None:
    background = item.background()
    style = background.style()
    assert style == Qt.BrushStyle.NoBrush


def _group_flags(*, groups: tuple[SongGroup, ...]) -> dict[str, bool]:
    marked: dict[str, bool] = {}
    for group in groups:
        marked[group.title] = group.has_template
    return marked


def _picker() -> SongPicker:
    _app()
    sunset = _song(name="Sunset Drive")
    ocean = _song(name="Ocean Waves")
    groups = (
        SongGroup(title="Ocean Waves", default_song=ocean, versions=(ocean,), has_template=False),
        SongGroup(title="Sunset Drive", default_song=sunset, versions=(sunset,), has_template=True),
    )
    return SongPicker(song_groups=groups)


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _save_song(*, db_path: Path, name: str) -> None:
    library = SongLibrary(path=str(db_path))
    song = _song(name=name)
    library.save(song=song)


def _save_template(*, db_path: Path, song_name: str) -> None:
    library = SongLibrary(path=str(db_path))
    song_id = library.find_id(name=song_name)
    store = SongTemplateStore(path=str(db_path))
    cuts = (SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=False),)
    store.save(
        song_id=song_id, name=song_name, source_path="sunset.xml", duration_seconds=1.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )


def _song(*, name: str) -> SongCuts:
    return SongCuts(
        name=name, source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="The Horizon",
    )
