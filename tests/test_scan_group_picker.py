import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QComboBox, QLineEdit, QPushButton
from scan_helpers import scan_videos
from video_builders import write_solid_video
from video_mashup.value_objects.scan_result import ScanResult
from video_mashup.views.tools_tab import ToolsTab


def test_scan_group_list_shows_existing_groups_sorted(tmp_path: Path) -> None:
    db_path = _grouped_library(tmp_path=tmp_path)
    tab = _tab(db_path=db_path)
    combo = tab.findChild(QComboBox, "scan_videos_group")
    names = _combo_names(combo=combo)
    assert names == ["beach", "sunset"]
    assert combo.currentText() == ""


def test_typed_new_group_name_is_passed_to_the_scan(tmp_path: Path) -> None:
    folder = tmp_path / "hike"
    folder.mkdir()
    fake = _FakeScan()
    tab = _tab(db_path=tmp_path / "fingerprints.sqlite3", scan_videos_command=fake)
    folder_input = tab.findChild(QLineEdit, "scan_videos_folder")
    folder_input.setText(str(folder))
    combo = tab.findChild(QComboBox, "scan_videos_group")
    combo.setEditText("forest")
    scan = tab.findChild(QPushButton, "scan_videos_button")
    scan.click()
    _wait(scan=scan)
    assert fake.calls[0]["group"] == "forest"


def test_empty_group_means_no_group(tmp_path: Path) -> None:
    folder = tmp_path / "hike"
    folder.mkdir()
    fake = _FakeScan()
    tab = _tab(db_path=tmp_path / "fingerprints.sqlite3", scan_videos_command=fake)
    folder_input = tab.findChild(QLineEdit, "scan_videos_folder")
    folder_input.setText(str(folder))
    combo = tab.findChild(QComboBox, "scan_videos_group")
    combo.setEditText("")
    scan = tab.findChild(QPushButton, "scan_videos_button")
    scan.click()
    _wait(scan=scan)
    assert fake.calls[0]["group"] is None


def test_group_list_refreshes_after_a_scan(tmp_path: Path) -> None:
    db_path = _grouped_library(tmp_path=tmp_path)
    folder = tmp_path / "forest"
    folder.mkdir()
    write_solid_video(path=folder / "clip.mp4", kind="circle", frame_count=8, fps=10.0)
    tab = _tab(db_path=db_path)
    combo = tab.findChild(QComboBox, "scan_videos_group")
    assert _combo_names(combo=combo) == ["beach", "sunset"]
    folder_input = tab.findChild(QLineEdit, "scan_videos_folder")
    folder_input.setText(str(folder))
    combo.setEditText("forest")
    scan = tab.findChild(QPushButton, "scan_videos_button")
    scan.click()
    _wait(scan=scan)
    assert _combo_names(combo=combo) == ["beach", "forest", "sunset"]
    assert combo.currentText() == "forest"


class _FakeScan:
    def __init__(self) -> None:
        self.calls = []

    def call(self, *, folder: str, sample_fps: float, db_path: str, group: str | None = None, progress=None):
        recorded = {"folder": folder, "sample_fps": sample_fps, "db_path": db_path, "group": group}
        self.calls.append(recorded)
        if progress is not None:
            progress(1, 1, "clip_a.mp4")
        return ScanResult(scanned=1, cached=0, copied=0, frames_stored=4, db_path=db_path)


def _grouped_library(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="checker", frame_count=8, fps=10.0)
    write_solid_video(path=sunset / "clip.mp4", kind="stripes", frame_count=8, fps=10.0)
    scan_videos(folder=beach, db_path=db_path, group="beach")
    scan_videos(folder=sunset, db_path=db_path, group="sunset")
    return db_path


def _combo_names(*, combo: QComboBox) -> list[str]:
    names = []
    index = 0
    while index < combo.count():
        names.append(combo.itemText(index))
        index = index + 1
    return names


def _wait(*, scan: QPushButton) -> None:
    app = QApplication.instance()
    steps = 0
    while scan.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1


def _tab(*, db_path: Path, scan_videos_command=None) -> ToolsTab:
    _app()
    return ToolsTab(db_path=str(db_path), scan_videos_command=scan_videos_command)


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
