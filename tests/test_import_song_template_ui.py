import os
import sqlite3
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QPushButton, QTableWidget
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.views.mashup_window import MashupWindow


def test_choose_xml_lists_quiet_tracks_and_prefills_title(tmp_path: Path) -> None:
    xml_path = _write_xml(folder=tmp_path)
    window = _window(db_path=tmp_path / "fingerprints.sqlite3", choose_xml_file=lambda: str(xml_path))
    choose = window.findChild(QPushButton, "choose_song_xml")
    choose.click()
    path_input = window.findChild(QLineEdit, "song_xml_path")
    assert path_input.text() == str(xml_path)
    quiet = window.findChild(QComboBox, "quiet_track")
    assert quiet.count() == 3
    assert quiet.itemText(1) == "Track 1: 1 clip"
    assert quiet.itemText(2) == "Track 2: 2 clips"
    title = window.findChild(QLineEdit, "import_song_title")
    assert title.text() == "sunset-drive"


def test_import_song_template_saves_quiet_cuts_and_refreshes_songs(tmp_path: Path) -> None:
    xml_path = _write_xml(folder=tmp_path)
    db_path = tmp_path / "fingerprints.sqlite3"
    window = _window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
    choose = window.findChild(QPushButton, "choose_song_xml")
    choose.click()
    quiet = window.findChild(QComboBox, "quiet_track")
    quiet.setCurrentIndex(1)
    title = window.findChild(QLineEdit, "import_song_title")
    title.setText("Sunset Drive")
    artist = window.findChild(QLineEdit, "import_song_artist")
    artist.setText("The Horizon")
    button = window.findChild(QPushButton, "import_song_button")
    button.click()
    status = window.findChild(QLabel, "import_song_status")
    assert status.text().startswith("Imported Sunset Drive (")
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="Sunset Drive")
    assert stored is not None
    assert stored.artist == "The Horizon"
    connection = sqlite3.connect(db_path)
    templates = connection.execute("SELECT name FROM song_templates").fetchall()
    cuts = connection.execute(
        "SELECT start_seconds, end_seconds, quiet FROM song_cuts ORDER BY position").fetchall()
    connection.close()
    assert templates == [("Sunset Drive",)]
    assert len(cuts) == 3
    assert cuts[0][2] == 1
    table = window.findChild(QTableWidget, "song_table")
    assert table.rowCount() == 1
    assert table.item(0, 0).text() == "Sunset Drive"


def test_import_links_template_to_existing_song(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    audio_path = str(tmp_path / "sunset.mp3")
    _save_song(db_path=db_path, audio_path=audio_path)
    xml_path = _write_xml(folder=tmp_path)
    window = _window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
    picker = window.findChild(QComboBox, "import_song_picker")
    assert picker.itemText(0) == "New song..."
    assert picker.itemText(1) == "The Horizon - Sunset Drive"
    picker.setCurrentIndex(1)
    title = window.findChild(QLineEdit, "import_song_title")
    artist = window.findChild(QLineEdit, "import_song_artist")
    assert title.text() == "Sunset Drive"
    assert artist.text() == "The Horizon"
    assert title.isEnabled() is False
    assert artist.isEnabled() is False
    template_name = window.findChild(QLineEdit, "import_template_name")
    template_name.setText("Sunset Drive (Version 2)")
    choose = window.findChild(QPushButton, "choose_song_xml")
    choose.click()
    button = window.findChild(QPushButton, "import_song_button")
    button.click()
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="Sunset Drive")
    assert stored is not None
    assert stored.artist == "The Horizon"
    assert stored.audio_path == audio_path
    song_id = library.find_id(name="Sunset Drive")
    connection = sqlite3.connect(db_path)
    songs = connection.execute("SELECT COUNT(*) FROM songs").fetchone()
    templates = connection.execute("SELECT name, song_id FROM song_templates").fetchall()
    connection.close()
    assert songs[0] == 1
    assert templates == [("Sunset Drive (Version 2)", song_id)]


def test_import_song_template_reports_missing_or_invalid_xml(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    button = window.findChild(QPushButton, "import_song_button")
    status = window.findChild(QLabel, "import_song_status")
    button.click()
    assert status.text() != ""
    path_input = window.findChild(QLineEdit, "song_xml_path")
    path_input.setText(str(tmp_path / "missing.xml"))
    title = window.findChild(QLineEdit, "import_song_title")
    title.setText("Sunset Drive")
    button.click()
    assert status.text() != ""
    broken = tmp_path / "broken.xml"
    broken.write_text("<not-xml")
    path_input.setText(str(broken))
    button.click()
    assert status.text() != ""


def _save_song(*, db_path: Path, audio_path: str) -> None:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="Sunset Drive", source_path="", audio_path=audio_path, duration_seconds=8.0,
        cuts=(), created_at="2024-01-02T00:00:00+00:00", artist="The Horizon")
    library.save(song=song)


def _window(*, db_path: Path, choose_xml_file=None) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
        choose_xml_file=choose_xml_file)


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _write_xml(*, folder: Path) -> Path:
    xml_path = folder / "sunset-drive.xml"
    xml_path.write_text(
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        "<track><clipitem><start>0</start><end>30</end></clipitem></track>"
        "<track><clipitem><start>30</start><end>60</end></clipitem>"
        "<clipitem><start>60</start><end>90</end></clipitem></track>"
        "</audio></media></sequence></xmeml>")
    return xml_path
