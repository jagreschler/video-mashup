import json
import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from mashup_output_helpers import timestamped_outputs
from one_date_helpers import clip
from short_library_helpers import scan
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QLabel, QPushButton, QSpinBox, QTabWidget,
)
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.views.mashup_window import MashupWindow


def test_seamless_make_writes_files_without_a_song(tmp_path: Path) -> None:
    db_path = _video_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-03"))
    window = _window(db_path=db_path)
    length = window.findChild(QSpinBox, "seamless_length")
    length.setValue(5)
    _click_make(window=window)
    status = window.findChild(QLabel, "seamless_status")
    json_files = timestamped_outputs(folder=tmp_path, ending="beach", extension="json")
    xml_files = timestamped_outputs(folder=tmp_path, ending="beach", extension="xml")
    assert len(json_files) == 1
    assert len(xml_files) == 1
    json_path = json_files[0]
    assert status.text().startswith("Made seamless mash-up (")
    plan = json.loads(json_path.read_text())
    assert len(plan["shots"]) > 0
    assert "song_name" not in plan or plan["song_name"] is None


def test_seamless_make_requires_a_source(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    _click_make(window=window)
    status = window.findChild(QLabel, "seamless_status")
    assert status.text() == "Choose a source before making a mash-up."
    assert len(timestamped_outputs(folder=tmp_path, ending="seamless", extension="json")) == 0


def test_seamless_date_warning_cancel_writes_nothing(tmp_path: Path) -> None:
    db_path = _video_library(tmp_path=tmp_path, dates=("2024-01-02", "2024-01-02"))
    confirm = _FakeConfirm(answers=[False])
    window = _window(db_path=db_path, confirm=confirm)
    dates = window.findChild(QCheckBox, "seamless_different_dates")
    dates.setChecked(True)
    length = window.findChild(QSpinBox, "seamless_length")
    length.setValue(5)
    _click_make(window=window)
    assert confirm.buttons == ["Make it anyway"]
    assert len(timestamped_outputs(folder=tmp_path, ending="beach", extension="json")) == 0
    assert len(timestamped_outputs(folder=tmp_path, ending="beach", extension="xml")) == 0


class _FakeConfirm:
    def __init__(self, *, answers: list[bool]) -> None:
        self.answers = answers
        self.buttons: list[str] = []

    def call(self, *, parent, message: str, button: str) -> bool:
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
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent), confirm_dialog=dialog,
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _click_make(*, window: MashupWindow) -> None:
    tabs = window.findChild(QTabWidget, "workflow_tabs")
    tabs.setCurrentIndex(1)
    button = window.findChild(QPushButton, "seamless_make")
    button.click()
    app = QApplication.instance()
    steps = 0
    while button.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1


def _video_library(*, tmp_path: Path, dates: tuple[str, str]) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / f"{dates[0]}-clip_a.mp4")
    clip(path=folder / f"{dates[1]}-clip_b.mp4")
    scan(folder=folder, db_path=db_path)
    return db_path
