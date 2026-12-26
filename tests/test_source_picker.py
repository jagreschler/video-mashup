import os

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QComboBox, QLabel, QLineEdit, QListWidget, QPushButton, QRadioButton,
)
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.views.add_videos_dialog import AddVideosDialog
from video_mashup.views.source_picker import SourcePicker
from video_mashup.views.video_preview_dialog import VideoPreviewDialog


def test_topic_mode_defaults_and_preview_lists_topic_videos() -> None:
    picker = _picker()
    topic = picker.findChild(QComboBox, "topic_combo")
    mode = picker.findChild(QRadioButton, "mode_topic")
    assert mode.isChecked() is True
    assert topic.itemText(0) == "beach (1 video)"
    assert picker.selected_topic() == "beach"
    assert picker.selected_video_names() == ()
    paths = picker.preview_paths()
    assert len(paths) == 1
    assert paths[0].endswith("clip_a.mp4")


def test_specific_videos_across_topics_and_remove_clear() -> None:
    picker = _picker()
    videos_mode = picker.findChild(QRadioButton, "mode_videos")
    videos_mode.setChecked(True)
    chosen = ("/clips/beach/clip_a.mp4", "/clips/hike/clip_b.mp4")
    picker.set_video_paths(paths=chosen)
    selected = picker.findChild(QListWidget, "selected_videos")
    assert picker.selected_topic() is None
    assert picker.selected_video_names() == chosen
    assert picker.preview_paths() == chosen
    assert selected.count() == 2
    selected.setCurrentRow(0)
    remove = picker.findChild(QPushButton, "remove_video")
    remove.click()
    assert picker.selected_video_names() == ("/clips/hike/clip_b.mp4",)
    clear = picker.findChild(QPushButton, "clear_videos")
    clear.click()
    assert picker.selected_video_names() == ()
    assert selected.count() == 0


def test_add_videos_dialog_search_keeps_checked_items() -> None:
    _app()
    dialog = AddVideosDialog(videos=_videos(), already_selected=("/clips/beach/clip_a.mp4",))
    search = dialog.findChild(QLineEdit, "video_search")
    choices = dialog.findChild(QListWidget, "video_choices")
    assert choices.count() == 2
    assert choices.item(0).checkState() == Qt.CheckState.Checked
    choices.item(1).setCheckState(Qt.CheckState.Checked)
    search.setText("hike")
    assert choices.count() == 1
    assert choices.item(0).text() == "/clips/hike/clip_b.mp4"
    assert choices.item(0).checkState() == Qt.CheckState.Checked
    search.setText("")
    assert choices.count() == 2
    assert dialog.selected_paths() == ("/clips/beach/clip_a.mp4", "/clips/hike/clip_b.mp4")


def test_video_preview_dialog_lists_paths() -> None:
    _app()
    paths = ("/clips/beach/clip_a.mp4", "/clips/hike/clip_b.mp4")
    dialog = VideoPreviewDialog(paths=paths)
    preview = dialog.findChild(QListWidget, "preview_list")
    count = dialog.findChild(QLabel, "preview_count")
    assert dialog.windowTitle() == "Selected videos"
    assert count.text() == "2 videos"
    assert preview.item(0).text() == "clip_a.mp4"
    assert preview.item(1).text() == "clip_b.mp4"


def _picker() -> SourcePicker:
    _app()
    topics = (("beach", 1), ("hike", 1))
    return SourcePicker(topics=topics, videos=_videos())


def _app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def _videos() -> tuple[CachedVideo, ...]:
    beach = CachedVideo(
        id=1, path="/clips/beach/clip_a.mp4", file_size=1, mtime_ns=1, fps=10.0,
        duration=8.0, sample_fps=2.0, group="beach", width=64, height=48,
    )
    hike = CachedVideo(
        id=2, path="/clips/hike/clip_b.mp4", file_size=1, mtime_ns=1, fps=10.0,
        duration=8.0, sample_fps=2.0, group="hike", width=64, height=48,
    )
    return (beach, hike)
