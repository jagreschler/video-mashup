import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QCheckBox, QGroupBox, QLabel, QPushButton, QSplitter, QTabWidget
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.views.mashup_window import MashupWindow


def test_music_and_seamless_controls_sit_in_titled_sections(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    tabs = window.findChild(QTabWidget, "workflow_tabs")
    music = tabs.widget(0)
    assert _titles(widget=music) == ("Sources", "Song", "Orientation", "Photos", "Output")
    dates = music.findChild(QCheckBox, "different_dates")
    dates_box = dates.parent()
    while dates_box is not None and isinstance(dates_box, QGroupBox) is False:
        dates_box = dates_box.parent()
    assert dates_box.title() == "Sources"
    _assert_outside(widget=music, button_name="make", status_name="status")
    seamless = tabs.widget(1)
    assert _titles(widget=seamless) == ("Sources", "Length", "Orientation", "Output")
    _assert_outside(widget=seamless, button_name="seamless_make", status_name="seamless_status")
    seamless_dates = seamless.findChild(QCheckBox, "seamless_different_dates")
    seamless_box = seamless_dates.parent()
    while seamless_box is not None and isinstance(seamless_box, QGroupBox) is False:
        seamless_box = seamless_box.parent()
    assert seamless_box.title() == "Sources"


def test_tools_subtabs_group_controls_and_leave_actions_outside(tmp_path: Path) -> None:
    window = _window(db_path=tmp_path / "fingerprints.sqlite3")
    tools = window.findChild(QTabWidget, "tools_subtabs")
    videos = tools.widget(0)
    assert _titles(widget=videos) == ("Video folder",)
    _assert_outside(widget=videos, button_name="scan_videos_button", status_name="scan_videos_status")
    audio = tools.widget(1)
    assert _titles(widget=audio) == ("Audio folder", "Scanned folders")
    _assert_outside(widget=audio, button_name="scan_audio_button", status_name="scan_audio_status")
    imported = tools.widget(2)
    assert _titles(widget=imported) == ("XML file", "Song", "Template")
    _assert_outside(widget=imported, button_name="import_song_button", status_name="import_song_status")
    linked = tools.widget(3)
    assert _titles(widget=linked) == ("Templates", "MP3s")
    _assert_outside(widget=linked, button_name="link_template_button", status_name="link_template_status")


def _titles(*, widget) -> tuple[str, ...]:
    splitter = widget.findChild(QSplitter)
    found = []
    if splitter is None:
        boxes = widget.findChildren(QGroupBox)
        for box in boxes:
            found.append(box.title())
        return tuple(found)
    index = 0
    while index < splitter.count():
        child = splitter.widget(index)
        if isinstance(child, QGroupBox) is True:
            found.append(child.title())
        index = index + 1
    return tuple(found)


def _assert_outside(*, widget, button_name: str, status_name: str) -> None:
    button = widget.findChild(QPushButton, button_name)
    button_boxed = isinstance(button.parent(), QGroupBox)
    assert button_boxed is False
    status = widget.findChild(QLabel, status_name)
    status_boxed = isinstance(status.parent(), QGroupBox)
    assert status_boxed is False


def _window(*, db_path: Path) -> MashupWindow:
    existing = QApplication.instance()
    if existing is None:
        QApplication([])
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(db_path=str(db_path), choices=choices, output_folder=str(db_path.parent))
