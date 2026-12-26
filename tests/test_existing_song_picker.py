import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import (
    QApplication, QCheckBox, QLabel, QLineEdit, QListWidget, QPushButton,
)
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.views.mashup_window import MashupWindow


def test_live_search_filters_by_title_or_artist(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive", artist="The Horizon")
    _save_song(db_path=db_path, name="Ocean Waves", artist="Blue Harbor")
    window = _window(db_path=db_path)
    results = window.findChild(QListWidget, "import_song_results")
    search = window.findChild(QLineEdit, "import_song_search")
    assert results.count() == 2
    search.setText("ocean")
    assert results.count() == 1
    assert results.item(0).text() == "Blue Harbor - Ocean Waves"
    search.setText("horizon")
    assert results.count() == 1
    assert results.item(0).text() == "The Horizon - Sunset Drive"
    search.setText("")
    assert results.count() == 2


def test_large_library_caps_results_and_shows_narrow_hint(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    index = 1
    while index <= 60:
        name = f"Song {index:02d}"
        _save_song(db_path=db_path, name=name, artist="The Horizon")
        index = index + 1
    window = _window(db_path=db_path)
    results = window.findChild(QListWidget, "import_song_results")
    hint = window.findChild(QLabel, "import_song_match_count")
    search = window.findChild(QLineEdit, "import_song_search")
    assert results.count() == 50
    assert hint.text() == "Showing 50 of 60 songs — type to narrow"
    search.setText("Song 07")
    assert results.count() == 1
    assert results.item(0).text() == "The Horizon - Song 07"
    assert hint.text() == ""


def test_existing_songs_hide_title_fields_until_new_song(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive", artist="The Horizon")
    window = _window(db_path=db_path)
    title = window.findChild(QLineEdit, "import_song_title")
    artist = window.findChild(QLineEdit, "import_song_artist")
    search = window.findChild(QLineEdit, "import_song_search")
    results = window.findChild(QListWidget, "import_song_results")
    toggle = window.findChild(QCheckBox, "import_new_song_toggle")
    assert title.isHidden() is True
    assert artist.isHidden() is True
    assert search.isHidden() is False
    assert results.isHidden() is False
    assert toggle.isChecked() is False
    toggle.setChecked(True)
    assert title.isHidden() is False
    assert artist.isHidden() is False
    assert search.isHidden() is True
    assert results.isHidden() is True


def test_new_song_toggle_imports_a_brand_new_song(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive", artist="The Horizon")
    xml_path = _write_xml(folder=tmp_path)
    window = _window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
    toggle = window.findChild(QCheckBox, "import_new_song_toggle")
    toggle.setChecked(True)
    choose = window.findChild(QPushButton, "choose_song_xml")
    choose.click()
    title = window.findChild(QLineEdit, "import_song_title")
    title.setText("Ocean Waves")
    artist = window.findChild(QLineEdit, "import_song_artist")
    artist.setText("Blue Harbor")
    button = window.findChild(QPushButton, "import_song_button")
    button.click()
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="Ocean Waves")
    assert stored is not None
    assert stored.artist == "Blue Harbor"


def test_import_without_selection_asks_for_a_song(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="Sunset Drive", artist="The Horizon")
    xml_path = _write_xml(folder=tmp_path)
    window = _window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
    choose = window.findChild(QPushButton, "choose_song_xml")
    choose.click()
    button = window.findChild(QPushButton, "import_song_button")
    button.click()
    status = window.findChild(QLabel, "import_song_status")
    assert status.text() == "Select a song or check New song."


def _save_song(*, db_path: Path, name: str, artist: str) -> None:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path="", audio_path=None, duration_seconds=8.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist=artist,
    )
    library.save(song=song)


def _window(*, db_path: Path, choose_xml_file=None) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
        choose_xml_file=choose_xml_file,
    )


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
