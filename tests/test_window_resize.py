import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.views.mashup_window import MashupWindow


def test_window_opens_at_520_and_can_resize_wider(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    assert window.minimumWidth() == 520
    assert window.width() == 520
    window.resize(900, window.height())
    assert window.width() == 900
    assert window.minimumWidth() == 520


def _window(*, db_path: Path) -> MashupWindow:
    _app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
