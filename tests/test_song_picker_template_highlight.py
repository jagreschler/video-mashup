import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLineEdit, QTableWidget
from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.song_picker import SongPicker


def test_load_ui_choices_marks_songs_with_template_count(tmp_path: Path) -> None:
    xml_path = _write_xml(folder=tmp_path)
    db_path = tmp_path / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    ocean = _song(name="Ocean Waves")
    library.save(song=ocean)
    importer = ImportSongXml()
    importer.call(xml_path=str(xml_path), db_path=str(db_path), name="Sunset Drive")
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
    sunset = _song(name="Sunset Drive", song_template_count=1)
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


def _write_xml(*, folder: Path) -> Path:
    xml_path = folder / "sunset.xml"
    xml_path.write_text(
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        "<track><clipitem><start>0</start><end>30</end></clipitem></track>"
        "</audio></media></sequence></xmeml>"
    )
    return xml_path


def _song(*, name: str, song_template_count: int = 0) -> SongCuts:
    return SongCuts(
        name=name, source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="The Horizon",
        song_template_count=song_template_count,
    )
