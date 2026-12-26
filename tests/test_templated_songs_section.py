import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QLabel, QTableWidget
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.song_picker import SongPicker
from video_mashup.views.templated_songs_section import TemplatedSongsSection


def test_templated_section_shows_only_templated_songs_and_count() -> None:
    _app()
    section = TemplatedSongsSection()
    section.set_song_groups(song_groups=_groups())
    label = section.findChild(QLabel, "templated_songs_label")
    table = section.findChild(QTableWidget, "templated_song_table")
    assert label.text() == "Songs with templates (1)"
    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "sunset"
    assert table.item(0, 1).text() == "0:06"
    assert table.isHidden() is False


def test_templated_section_shows_empty_state_when_none_have_templates() -> None:
    _app()
    section = TemplatedSongsSection()
    section.set_song_groups(song_groups=_plain_groups())
    label = section.findChild(QLabel, "templated_songs_label")
    empty = section.findChild(QLabel, "templated_songs_empty")
    table = section.findChild(QTableWidget, "templated_song_table")
    assert label.text() == "Songs with templates (0)"
    assert empty.text() == "No songs with templates yet."
    assert empty.isHidden() is False
    assert table.isHidden() is True


def test_templated_selection_updates_picker_and_clears_the_other_table() -> None:
    picker = _picker()
    templated = picker.findChild(QTableWidget, "templated_song_table")
    songs = picker.findChild(QTableWidget, "song_table")
    templated.selectRow(0)
    assert picker.selected_song_name() == "sunset"
    assert len(songs.selectedItems()) == 0
    songs.selectRow(0)
    assert picker.selected_song_name() == "beach"
    assert len(templated.selectedItems()) == 0


def test_song_picker_refreshes_templated_section_when_a_template_is_added() -> None:
    picker = _picker(groups=_plain_groups())
    label = picker.findChild(QLabel, "templated_songs_label")
    table = picker.findChild(QTableWidget, "templated_song_table")
    assert label.text() == "Songs with templates (0)"
    assert table.rowCount() == 0
    picker.set_song_groups(song_groups=_groups())
    assert label.text() == "Songs with templates (1)"
    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "sunset"
    assert picker.selected_song_name() == "beach"


def _picker(*, groups: tuple[SongGroup, ...] | None = None) -> SongPicker:
    _app()
    chosen = _groups()
    if groups is not None:
        chosen = groups
    return SongPicker(song_groups=chosen)


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _groups() -> tuple[SongGroup, ...]:
    beach = _song(name="beach", seconds=8.0)
    sunset = _song(name="sunset", seconds=6.0, song_template_count=1)
    ocean = _song(name="ocean", seconds=12.0)
    return (
        SongGroup(title="beach", default_song=beach, versions=(beach,), has_template=False),
        SongGroup(title="sunset", default_song=sunset, versions=(sunset,), has_template=True),
        SongGroup(title="ocean", default_song=ocean, versions=(ocean,), has_template=False),
    )


def _plain_groups() -> tuple[SongGroup, ...]:
    beach = _song(name="beach", seconds=8.0)
    sunset = _song(name="sunset", seconds=6.0)
    return (
        SongGroup(title="beach", default_song=beach, versions=(beach,), has_template=False),
        SongGroup(title="sunset", default_song=sunset, versions=(sunset,), has_template=False),
    )


def _song(*, name: str, seconds: float, song_template_count: int = 0) -> SongCuts:
    return SongCuts(
        name=name, source_path=f"{name}.mp4", audio_path=None,
        duration_seconds=seconds, cuts=(), created_at="2026-01-01T00:00:00+00:00",
        song_template_count=song_template_count,
    )
