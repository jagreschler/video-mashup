import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QListWidget, QPushButton
from video_builders import write_solid_video
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.views.source_picker import SourcePicker
from video_mashup.views.video_preview_dialog import VideoPreviewDialog


def test_preview_dialog_shows_icon_grid_with_filename_and_tooltip(tmp_path: Path) -> None:
    _app()
    video_path = tmp_path / "beach.mp4"
    write_solid_video(path=video_path, kind="circle", frame_count=20, fps=10.0)
    dialog = VideoPreviewDialog(paths=(str(video_path),))
    preview = dialog.findChild(QListWidget, "preview_list")
    item = preview.item(0)
    assert preview.viewMode() == QListWidget.ViewMode.IconMode
    assert item.text() == "beach.mp4"
    assert item.toolTip() == str(video_path)
    assert item.data(Qt.ItemDataRole.UserRole) == str(video_path)
    icon = item.icon()
    assert icon.isNull() is False


def test_preview_dialog_loads_real_thumbnail_from_video(tmp_path: Path) -> None:
    _app()
    video_path = tmp_path / "sunset.mp4"
    write_solid_video(path=video_path, kind="circle", frame_count=20, fps=10.0, width=320, height=180)
    dialog = VideoPreviewDialog(paths=(str(video_path),))
    dialog.load_all_thumbnails()
    preview = dialog.findChild(QListWidget, "preview_list")
    item = preview.item(0)
    pixmap = item.icon().pixmap(160, 90)
    assert pixmap.isNull() is False
    image = pixmap.toImage()
    color = image.pixelColor(80, 45)
    assert color.green() > 80


def test_preview_dialog_keeps_placeholder_for_missing_file(tmp_path: Path) -> None:
    _app()
    missing = tmp_path / "hike.mp4"
    dialog = VideoPreviewDialog(paths=(str(missing),))
    dialog.load_all_thumbnails()
    preview = dialog.findChild(QListWidget, "preview_list")
    item = preview.item(0)
    pixmap = item.icon().pixmap(160, 90)
    assert pixmap.isNull() is False
    image = pixmap.toImage()
    color = image.pixelColor(80, 45)
    assert color.red() < 50
    assert color.green() < 50
    assert color.blue() < 50


def test_source_picker_opens_preview_dialog_with_selected_paths(monkeypatch) -> None:
    opened: dict[str, object] = {}

    def fake_exec(dialog: VideoPreviewDialog) -> int:
        opened["dialog"] = dialog
        return 0

    monkeypatch.setattr(VideoPreviewDialog, "exec", fake_exec)
    picker = _picker()
    preview = picker.findChild(QPushButton, "preview_files")
    preview.click()
    dialog = opened["dialog"]
    listing = dialog.findChild(QListWidget, "preview_list")
    item = listing.item(0)
    assert listing.count() == 1
    assert item.text() == "clip_a.mp4"
    assert item.data(Qt.ItemDataRole.UserRole) == "/clips/beach/clip_a.mp4"


def _picker() -> SourcePicker:
    _app()
    topics = (("beach", 1),)
    video = CachedVideo(
        id=1, path="/clips/beach/clip_a.mp4", file_size=1, mtime_ns=1, fps=10.0,
        duration=8.0, sample_fps=2.0, group="beach", width=64, height=48,
    )
    return SourcePicker(topics=topics, videos=(video,))


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])
