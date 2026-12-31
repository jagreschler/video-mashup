import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QLineEdit, QListWidget, QPushButton
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.ui_preferences import UiPreferences
from video_mashup.views.mashup_window import MashupWindow


def test_photo_folders_are_remembered_in_the_next_window(tmp_path: Path) -> None:
    hike = tmp_path / "hike"
    hike.mkdir()
    prefs_path = tmp_path / "prefs.ini"
    window = _window(
        tmp_path=tmp_path, prefs_path=prefs_path, choose_photo_folder=lambda: str(hike),
    )
    add = window.findChild(QPushButton, "add_photo_folder")
    add.click()
    window.close()
    again = _window(tmp_path=tmp_path, prefs_path=prefs_path)
    folders = again.findChild(QListWidget, "photo_folder_list")
    assert folders.count() == 1
    assert folders.item(0).text() == str(hike)


def test_photo_cutoff_is_remembered_in_the_next_window(tmp_path: Path) -> None:
    prefs_path = tmp_path / "prefs.ini"
    window = _window(tmp_path=tmp_path, prefs_path=prefs_path)
    cutoff = window.findChild(QLineEdit, "photo_under")
    cutoff.setText("3.5")
    cutoff.editingFinished.emit()
    window.close()
    again = _window(tmp_path=tmp_path, prefs_path=prefs_path)
    remembered = again.findChild(QLineEdit, "photo_under")
    assert remembered.text() == "3.5"


def test_output_folder_is_remembered_in_the_next_window(tmp_path: Path) -> None:
    chosen = tmp_path / "sunset"
    chosen.mkdir()
    prefs_path = tmp_path / "prefs.ini"
    window = _window(
        tmp_path=tmp_path, prefs_path=prefs_path, choose_output_folder=lambda: str(chosen),
    )
    button = window.findChild(QPushButton, "choose_output_folder")
    button.click()
    window.close()
    again = _window(tmp_path=tmp_path, prefs_path=prefs_path)
    shown = again.findChild(QLineEdit, "output_folder")
    assert shown.text() == str(chosen.resolve())


def test_garbage_saved_cutoff_falls_back_to_four(tmp_path: Path) -> None:
    prefs_path = tmp_path / "prefs.ini"
    preferences = UiPreferences(path=str(prefs_path))
    preferences.save_photo_under(text="nope")
    window = _window(tmp_path=tmp_path, prefs_path=prefs_path)
    cutoff = window.findChild(QLineEdit, "photo_under")
    assert cutoff.text() == "4"


def _window(
    *, tmp_path: Path, prefs_path: Path, choose_photo_folder=None, choose_output_folder=None,
) -> MashupWindow:
    _app()
    db_path = tmp_path / "fingerprints.sqlite3"
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    preferences = UiPreferences(path=str(prefs_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(tmp_path),
        preferences=preferences, choose_photo_folder=choose_photo_folder,
        choose_output_folder=choose_output_folder,
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
