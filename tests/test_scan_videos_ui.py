import os
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication, QComboBox, QLabel, QLineEdit, QPushButton, QTabWidget
from video_builders import patterned_frame, write_video
from video_mashup.commands.scan_videos import ScanVideos
from video_mashup.value_objects.scan_result import ScanResult
from video_mashup.views.tools_tab import ToolsTab


def test_tools_has_scan_videos_subtab_and_controls(tmp_path: Path) -> None:
    tab = _tab(db_path=tmp_path / "fingerprints.sqlite3")
    tabs = tab.findChild(QTabWidget, "tools_subtabs")
    assert tabs is not None
    assert tabs.count() == 4
    assert tabs.tabText(0) == "Scan Videos"
    assert tab.findChild(QLineEdit, "scan_videos_folder") is not None
    group_label = tab.findChild(QLabel, "scan_videos_group_label")
    assert group_label is not None
    assert group_label.text() == "Group (optional)"
    group_input = tab.findChild(QComboBox, "scan_videos_group")
    assert group_input is not None
    assert group_input.isEditable() is True
    assert tab.findChild(QPushButton, "scan_videos_button") is not None
    assert tab.findChild(QLabel, "scan_videos_status") is not None


def test_scan_videos_reports_empty_or_missing_folder(tmp_path: Path) -> None:
    tab = _tab(db_path=tmp_path / "fingerprints.sqlite3")
    scan = tab.findChild(QPushButton, "scan_videos_button")
    status = tab.findChild(QLabel, "scan_videos_status")
    scan.click()
    assert status.text() == "Choose a folder of video files."
    folder_input = tab.findChild(QLineEdit, "scan_videos_folder")
    folder_input.setText(str(tmp_path / "missing-videos"))
    scan.click()
    assert status.text() == "Video folder not found."


def test_scan_videos_calls_command_and_notifies(tmp_path: Path) -> None:
    folder = tmp_path / "hike"
    folder.mkdir()
    changed = {"count": 0}
    fake = _FakeScan()

    def on_changed() -> None:
        changed["count"] = changed["count"] + 1

    tab = _tab(db_path=tmp_path / "fingerprints.sqlite3", on_videos_changed=on_changed, scan_videos_command=fake)
    folder_input = tab.findChild(QLineEdit, "scan_videos_folder")
    folder_input.setText(str(folder))
    group_input = tab.findChild(QComboBox, "scan_videos_group")
    group_input.setEditText("  beach  ")
    scan = tab.findChild(QPushButton, "scan_videos_button")
    scan.click()
    _wait(scan=scan)
    status = tab.findChild(QLabel, "scan_videos_status")
    assert fake.calls[0]["folder"] == str(folder)
    assert fake.calls[0]["group"] == "beach"
    assert "Scanned 1 video(s), 0 cached, 0 duplicate(s), 4 frame(s) stored." in status.text()
    assert changed["count"] >= 1
    group_input.setEditText("   ")
    scan.click()
    _wait(scan=scan)
    assert fake.calls[1]["group"] is None


def test_scan_videos_progress_callback_runs_for_each_video(tmp_path: Path) -> None:
    folder = tmp_path / "sunset"
    folder.mkdir()
    _clip(path=folder / "clip_a.mp4")
    _clip(path=folder / "clip_b.mp4")
    seen = []

    def progress(index: int, total: int, relative_path: str) -> None:
        seen.append((index, total, relative_path))

    scan_videos_command = ScanVideos()
    scan_videos_command.call(
        folder=str(folder), sample_fps=1.0, db_path=str(tmp_path / "fingerprints.sqlite3"), progress=progress,
    )
    assert seen == [(1, 2, "clip_a.mp4"), (2, 2, "clip_b.mp4")]


class _FakeScan:
    def __init__(self) -> None:
        self.calls = []

    def call(self, *, folder: str, sample_fps: float, db_path: str, group: str | None = None, progress=None):
        recorded = {"folder": folder, "sample_fps": sample_fps, "db_path": db_path, "group": group}
        self.calls.append(recorded)
        if progress is not None:
            progress(1, 1, "clip_a.mp4")
        return ScanResult(scanned=1, cached=0, copied=0, frames_stored=4, db_path=db_path)


def _clip(*, path: Path) -> None:
    frames = [patterned_frame(kind="checker")] * 4
    write_video(path=path, frames=frames, fps=10.0)


def _wait(*, scan: QPushButton) -> None:
    app = QApplication.instance()
    steps = 0
    while scan.isEnabled() is False and steps < 500:
        app.processEvents()
        time.sleep(0.01)
        steps = steps + 1


def _tab(*, db_path: Path, on_videos_changed=None, scan_videos_command=None) -> ToolsTab:
    _app()
    return ToolsTab(
        db_path=str(db_path), on_videos_changed=on_videos_changed, scan_videos_command=scan_videos_command,
    )


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
