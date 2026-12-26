import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLineEdit, QTableWidget, QWidget
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_group import SongGroup
from video_mashup.views.song_picker import SongPicker


def test_table_shows_one_row_per_song_group() -> None:
    picker = _picker()
    table = picker.findChild(QTableWidget, "song_table")
    assert table.rowCount() == 3
    assert table.item(0, 0).text() == "hike"
    assert table.item(1, 0).text() == "ocean"
    assert table.item(2, 0).text() == "sunset"
    assert table.item(2, 1).text() == "0:04"
    title_align = table.item(2, 0).textAlignment()
    length_align = table.item(2, 1).textAlignment()
    assert title_align & Qt.AlignmentFlag.AlignLeft
    assert length_align & Qt.AlignmentFlag.AlignRight
    assert picker.selected_song_name() == "2024-05-01-hike-v1"


def test_search_filters_rows_and_handles_no_matches() -> None:
    picker = _picker()
    search = picker.findChild(QLineEdit, "song_search")
    table = picker.findChild(QTableWidget, "song_table")
    search.setText("SUN")
    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "sunset"
    search.setText("v2")
    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "sunset"
    search.setText("zzz")
    assert table.rowCount() == 0
    assert picker.selected_song_name() is None


def test_default_version_is_v1() -> None:
    picker = _picker()
    table = picker.findChild(QTableWidget, "song_table")
    version = picker.findChild(QComboBox, "song_version")
    table.selectRow(2)
    assert version.currentData() == "2024-05-01-sunset-v1"
    assert picker.selected_song_name() == "2024-05-01-sunset-v1"


def test_advanced_toggle_shows_version_and_switching_changes_selection() -> None:
    picker = _picker()
    table = picker.findChild(QTableWidget, "song_table")
    toggle = picker.findChild(QCheckBox, "advanced_toggle")
    panel = picker.findChild(QWidget, "advanced_panel")
    version = picker.findChild(QComboBox, "song_version")
    table.selectRow(2)
    assert toggle.isChecked() is False
    assert panel.isHidden() is True
    toggle.setChecked(True)
    assert panel.isHidden() is False
    version.setCurrentIndex(1)
    assert picker.selected_song_name() == "2024-05-02-sunset-v2"
    toggle.setChecked(False)
    assert panel.isHidden() is True


def _picker() -> SongPicker:
    _app()
    return SongPicker(song_groups=_groups())


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _groups() -> tuple[SongGroup, ...]:
    hike = _song(name="2024-05-01-hike-v1", seconds=8.0)
    ocean = _song(name="ocean", seconds=12.0)
    sunset_v1 = _song(name="2024-05-01-sunset-v1", seconds=4.0)
    sunset_v2 = _song(name="2024-05-02-sunset-v2", seconds=5.0)
    return (
        SongGroup(title="hike", default_song=hike, versions=(hike,)),
        SongGroup(title="ocean", default_song=ocean, versions=(ocean,)),
        SongGroup(title="sunset", default_song=sunset_v1, versions=(sunset_v1, sunset_v2)),
    )


def _song(*, name: str, seconds: float) -> SongCuts:
    return SongCuts(
        name=name, source_path=f"{name}.mp4", audio_path=None,
        duration_seconds=seconds, cuts=(1.0,), created_at="2024-01-01",
    )
