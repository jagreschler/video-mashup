import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from mashup_output_helpers import timestamped_outputs
from one_date_helpers import clip
from short_library_helpers import full_library, scan
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QSpinBox
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.views.music_video_tab import MusicVideoTab
from video_mashup.views.seamless_video_tab import SeamlessVideoTab


def test_both_tabs_show_the_resolved_output_folder(tmp_path: Path) -> None:
    folder = tmp_path / "exports"
    folder.mkdir()
    music = _music(db_path=tmp_path / "fingerprints.sqlite3", output_folder=str(folder))
    seamless = _seamless(db_path=tmp_path / "empty.sqlite3", output_folder=".")
    music_input = music.findChild(QLineEdit, "output_folder")
    seamless_input = seamless.findChild(QLineEdit, "seamless_output_folder")
    assert music_input.text() == str(folder.resolve())
    assert seamless_input.text() == str(Path(".").resolve())


def test_choose_folder_updates_the_displayed_path(tmp_path: Path) -> None:
    chosen = tmp_path / "chosen"
    chosen.mkdir()
    music = _music(db_path=tmp_path / "fingerprints.sqlite3", choose_output_folder=lambda: str(chosen))
    seamless = _seamless(db_path=tmp_path / "empty.sqlite3", choose_output_folder=lambda: str(chosen))
    music_button = music.findChild(QPushButton, "choose_output_folder")
    seamless_button = seamless.findChild(QPushButton, "seamless_choose_output_folder")
    music_button.click()
    seamless_button.click()
    music_input = music.findChild(QLineEdit, "output_folder")
    seamless_input = seamless.findChild(QLineEdit, "seamless_output_folder")
    assert music_input.text() == str(chosen)
    assert seamless_input.text() == str(chosen)


def test_music_make_writes_into_the_chosen_folder(tmp_path: Path) -> None:
    db_path = full_library(tmp_path=tmp_path)
    chosen = tmp_path / "chosen"
    chosen.mkdir()
    tab = _music(db_path=db_path, output_folder=str(tmp_path), choose_output_folder=lambda: str(chosen))
    button = tab.findChild(QPushButton, "choose_output_folder")
    button.click()
    make = tab.findChild(QPushButton, "make")
    make.click()
    _wait_enabled(button=make)
    assert len(timestamped_outputs(folder=chosen, ending="beach-sunset", extension="json")) == 1
    assert len(timestamped_outputs(folder=chosen, ending="beach-sunset", extension="xml")) == 1
    assert len(timestamped_outputs(folder=tmp_path, ending="beach-sunset", extension="json")) == 0


def test_seamless_make_writes_into_the_chosen_folder(tmp_path: Path) -> None:
    db_path = _videos(tmp_path=tmp_path)
    chosen = tmp_path / "chosen"
    chosen.mkdir()
    tab = _seamless(db_path=db_path, output_folder=str(tmp_path), choose_output_folder=lambda: str(chosen))
    length = tab.findChild(QSpinBox, "seamless_length")
    length.setValue(5)
    button = tab.findChild(QPushButton, "seamless_choose_output_folder")
    button.click()
    make = tab.findChild(QPushButton, "seamless_make")
    make.click()
    _wait_enabled(button=make)
    assert len(timestamped_outputs(folder=chosen, ending="beach", extension="json")) == 1
    assert len(timestamped_outputs(folder=chosen, ending="beach", extension="xml")) == 1
    assert len(timestamped_outputs(folder=tmp_path, ending="beach", extension="json")) == 0


def _music(*, db_path: Path, output_folder: str = ".", choose_output_folder=None) -> MusicVideoTab:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MusicVideoTab(
        db_path=str(db_path), choices=choices, output_folder=output_folder,
        choose_output_folder=choose_output_folder,
    )


def _seamless(*, db_path: Path, output_folder: str = ".", choose_output_folder=None) -> SeamlessVideoTab:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return SeamlessVideoTab(
        db_path=str(db_path), choices=choices, output_folder=output_folder,
        choose_output_folder=choose_output_folder,
    )


def _videos(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-03-clip_b.mp4")
    scan(folder=folder, db_path=db_path)
    return db_path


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
