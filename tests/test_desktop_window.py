import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from mashup_output_helpers import timestamped_outputs
from one_date_helpers import clip, song
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QLabel, QPushButton, QRadioButton, QTableWidget
from short_library_helpers import full_library, scan, short_library
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.views.mashup_window import MashupWindow


def test_window_loads_choices_and_defaults(tmp_path: Path) -> None:
    db_path = _folder_library(tmp_path=tmp_path)
    window = _window(db_path=db_path)
    topic = window.findChild(QComboBox, "topic_combo")
    songs = window.findChild(QTableWidget, "song_table")
    landscape = window.findChild(QRadioButton, "landscape")
    dates = window.findChild(QCheckBox, "different_dates")
    mode = window.findChild(QRadioButton, "mode_topic")
    assert topic.itemText(0) == "beach (2 videos)"
    assert mode.isChecked() is True
    assert songs.item(0, 0).text() == "sunset"
    assert songs.item(0, 1).text() == "0:04"
    assert landscape.isChecked() is True
    assert dates.isChecked() is False


def test_make_writes_files_and_updates_status(tmp_path: Path) -> None:
    db_path = full_library(tmp_path=tmp_path)
    window = _window(db_path=db_path)
    _click_make(window=window)
    status = window.findChild(QLabel, "status")
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="json")) == 1
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="xml")) == 1
    assert status.text().startswith("Made sunset (")
    assert "0:04" in status.text()


def test_date_warning_cancel_and_confirm(tmp_path: Path) -> None:
    db_path = _one_date_library(tmp_path=tmp_path)
    cancel = _FakeConfirm(answers=[False])
    window = _window(db_path=db_path, confirm=cancel)
    dates = window.findChild(QCheckBox, "different_dates")
    dates.setChecked(True)
    _click_make(window=window)
    assert cancel.buttons == ["Make it anyway"]
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="json")) == 0
    confirm = _FakeConfirm(answers=[True])
    window = _window(db_path=db_path, confirm=confirm)
    dates = window.findChild(QCheckBox, "different_dates")
    dates.setChecked(True)
    _click_make(window=window)
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="xml")) == 1


def test_short_warning_cancel_and_confirm(tmp_path: Path) -> None:
    db_path = short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    cancel = _FakeConfirm(answers=[False])
    window = _window(db_path=db_path, confirm=cancel)
    _click_make(window=window)
    assert "The shorter one would be 0:08." in cancel.messages[0]
    assert cancel.buttons == ["Make the shorter one"]
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="json")) == 0
    confirm = _FakeConfirm(answers=[True])
    window = _window(db_path=db_path, confirm=confirm)
    _click_make(window=window)
    status = window.findChild(QLabel, "status")
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="xml")) == 1
    assert "0:08" in status.text()


def test_both_warnings_then_make_the_shorter_video(tmp_path: Path) -> None:
    db_path = short_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    confirm = _FakeConfirm(answers=[True, True])
    window = _window(db_path=db_path, confirm=confirm)
    dates = window.findChild(QCheckBox, "different_dates")
    dates.setChecked(True)
    _click_make(window=window)
    assert confirm.buttons == ["Make it anyway", "Make the shorter one"]
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="json")) == 1
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="xml")) == 1


class _FakeConfirm:
    def __init__(self, *, answers: list[bool]) -> None:
        self.answers = answers
        self.messages: list[str] = []
        self.buttons: list[str] = []

    def call(self, *, parent, message: str, button: str) -> bool:
        self.messages.append(message)
        self.buttons.append(button)
        answer = self.answers.pop(0)
        return answer


def _window(*, db_path: Path, confirm=None) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    dialog = confirm
    if dialog is None:
        dialog = _FakeConfirm(answers=[])
    return MashupWindow(db_path=str(db_path), choices=choices, output_folder=str(db_path.parent), confirm_dialog=dialog)


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _click_make(*, window: MashupWindow) -> None:
    button = window.findChild(QPushButton, "make")
    button.click()
    app = QApplication.instance()
    steps = 0
    while button.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1


def _folder_library(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    nested = folder / "2024" / "01"
    nested.mkdir(parents=True)
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=nested / "2024-01-03-clip_b.mp4")
    scan(folder=folder, db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def _one_date_library(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-02-clip_b.mp4")
    scan(folder=folder, db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path
