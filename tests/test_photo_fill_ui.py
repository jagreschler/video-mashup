import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from short_library_helpers import full_library
from PySide6.QtWidgets import QApplication, QLineEdit, QListWidget, QPushButton
from video_mashup.commands.make_mashup import MakeMashup
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.views.music_video_tab import MusicVideoTab


def test_empty_photo_folder_list_passes_no_photo_folders(tmp_path: Path, monkeypatch) -> None:
    captured = {}
    _capture_make(monkeypatch=monkeypatch, captured=captured)
    tab = _tab(db_path=full_library(tmp_path=tmp_path), tmp_path=tmp_path)
    make = tab.findChild(QPushButton, "make")
    make.click()
    _wait_captured(captured=captured)
    _wait_enabled(button=make)
    assert captured["photo_folders"] == ()


def test_photo_folders_and_cutoff_are_passed_to_make_mashup(tmp_path: Path, monkeypatch) -> None:
    captured = {}
    _capture_make(monkeypatch=monkeypatch, captured=captured)
    db_path = full_library(tmp_path=tmp_path)
    hike = tmp_path / "hike"
    sunset = tmp_path / "sunset"
    hike.mkdir()
    sunset.mkdir()
    folders = [str(hike), str(sunset)]
    tab = _tab(
        db_path=db_path, tmp_path=tmp_path,
        choose_photo_folder=lambda: folders.pop(0),
    )
    add = tab.findChild(QPushButton, "add_photo_folder")
    add.click()
    add.click()
    cutoff = tab.findChild(QLineEdit, "photo_under")
    cutoff.setText("3.5")
    make = tab.findChild(QPushButton, "make")
    make.click()
    _wait_captured(captured=captured)
    _wait_enabled(button=make)
    assert captured["photo_folders"] == (str(hike), str(sunset))
    assert captured["photo_under"] == 3.5


def test_invalid_photo_cutoff_shows_a_warning_and_does_not_make(tmp_path: Path, monkeypatch) -> None:
    captured = {}
    _capture_make(monkeypatch=monkeypatch, captured=captured)
    warnings = []
    tab = _tab(
        db_path=full_library(tmp_path=tmp_path), tmp_path=tmp_path,
        warn=lambda message: warnings.append(message),
    )
    cutoff = tab.findChild(QLineEdit, "photo_under")
    cutoff.setText("0")
    make = tab.findChild(QPushButton, "make")
    make.click()
    assert len(warnings) == 1
    assert "greater than 0" in warnings[0]
    assert captured == {}
    cutoff.setText("nope")
    make.click()
    assert len(warnings) == 2
    assert captured == {}


def test_missing_photos_show_a_warning_dialog(tmp_path: Path) -> None:
    warnings = []
    empty = tmp_path / "hike"
    empty.mkdir()
    tab = _tab(
        db_path=full_library(tmp_path=tmp_path), tmp_path=tmp_path,
        choose_photo_folder=lambda: str(empty),
        warn=lambda message: warnings.append(message),
    )
    add = tab.findChild(QPushButton, "add_photo_folder")
    add.click()
    make = tab.findChild(QPushButton, "make")
    make.click()
    _wait_enabled(button=make)
    assert warnings == ["No photos found in the given folders"]
    folders = tab.findChild(QListWidget, "photo_folder_list")
    assert folders.count() == 1


def _capture_make(*, monkeypatch, captured: dict) -> None:
    def fake_call(self, **kwargs):
        captured.update(kwargs)
        return _FakeMade()

    monkeypatch.setattr(MakeMashup, "call", fake_call)


class _FakeMade:
    duration_seconds = 4.0
    shot_count = 2
    output_path = "out.xml"


def _tab(*, db_path: Path, tmp_path: Path, choose_photo_folder=None, warn=None) -> MusicVideoTab:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MusicVideoTab(
        db_path=str(db_path), choices=choices, output_folder=str(tmp_path),
        choose_photo_folder=choose_photo_folder, warn=warn,
    )


def _wait_captured(*, captured: dict) -> None:
    app = _app()
    steps = 0
    while "photo_folders" not in captured and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1


def _wait_enabled(*, button: QPushButton) -> None:
    app = _app()
    steps = 0
    while button.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
