import os
import sqlite3
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from import_song_template_helpers import import_window, save_song, write_plain_xml
from PySide6.QtWidgets import QComboBox, QLabel, QLineEdit, QListWidget, QPushButton, QTableWidget
from song_xml_video_helpers import video_linked_song_xml
from video_mashup.repositories.song_library import SongLibrary


def test_choose_xml_lists_quiet_tracks_and_prefills_title(tmp_path: Path) -> None:
    xml_path = write_plain_xml(folder=tmp_path)
    window = import_window(db_path=tmp_path / "fingerprints.sqlite3", choose_xml_file=lambda: str(xml_path))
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
    xml_path = write_plain_xml(folder=tmp_path)
    db_path = tmp_path / "fingerprints.sqlite3"
    window = import_window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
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
    save_song(db_path=db_path, audio_path=audio_path)
    xml_path = write_plain_xml(folder=tmp_path)
    window = import_window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
    results = window.findChild(QListWidget, "import_song_results")
    assert results.count() == 1
    assert results.item(0).text() == "The Horizon - Sunset Drive"
    results.setCurrentRow(0)
    title = window.findChild(QLineEdit, "import_song_title")
    artist = window.findChild(QLineEdit, "import_song_artist")
    assert title.isHidden() is True
    assert artist.isHidden() is True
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
    window = import_window(db_path=tmp_path / "fingerprints.sqlite3")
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


def test_import_ignores_video_clips_and_shows_a_warning(tmp_path: Path) -> None:
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(video_linked_song_xml())
    db_path = tmp_path / "fingerprints.sqlite3"
    window = import_window(db_path=db_path, choose_xml_file=lambda: str(xml_path))
    choose = window.findChild(QPushButton, "choose_song_xml")
    choose.click()
    status = window.findChild(QLabel, "import_song_status")
    assert "4 video clip(s)" in status.text()
    quiet = window.findChild(QComboBox, "quiet_track")
    assert quiet.count() == 3
    assert quiet.itemText(1) == "Track 1: 2 clips"
    assert quiet.itemText(2) == "Track 2: 20 clips"
    quiet.setCurrentIndex(1)
    title = window.findChild(QLineEdit, "import_song_title")
    title.setText("Sunset Drive")
    button = window.findChild(QPushButton, "import_song_button")
    button.click()
    assert "warning: ignored 4 video clip(s)" in status.text()
    connection = sqlite3.connect(db_path)
    cuts = connection.execute("SELECT start_seconds, end_seconds FROM song_cuts").fetchall()
    connection.close()
    assert len(cuts) == 22
