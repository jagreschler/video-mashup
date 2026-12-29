from PySide6.QtWidgets import (
    QComboBox, QDialog, QHBoxLayout, QListWidget, QPushButton, QRadioButton, QVBoxLayout, QWidget,
)

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.views.add_videos_dialog import AddVideosDialog
from video_mashup.views.fill_topic_combo import FillTopicCombo
from video_mashup.views.topic_video_paths import TopicVideoPaths
from video_mashup.views.video_preview_dialog import VideoPreviewDialog


class SourcePicker(QWidget):
    def __init__(self, *, topics: tuple[tuple[str, int], ...], videos: tuple[CachedVideo, ...]) -> None:
        super().__init__()
        self._topics = topics
        self._videos = videos
        self._paths: tuple[str, ...] = ()
        self._build()
        self._show_mode()

    def selected_topic(self) -> str | None:
        if self._mode_videos.isChecked() is True:
            return None
        return self._topic.currentData()

    def selected_video_names(self) -> tuple[str, ...]:
        if self._mode_topic.isChecked() is True:
            return ()
        return self._paths

    def preview_paths(self) -> tuple[str, ...]:
        if self._mode_topic.isChecked() is True:
            topic = self.selected_topic()
            if topic is None:
                return ()
            finder = TopicVideoPaths()
            return finder.call(videos=self._videos, topic=topic)
        return self._paths

    def set_library(self, *, topics: tuple[tuple[str, int], ...], videos: tuple[CachedVideo, ...]) -> None:
        current = self._topic.currentData()
        self._topics = topics
        self._videos = videos
        filler = FillTopicCombo()
        filler.call(combo=self._topic, topics=self._topics, current=current)

    def set_video_paths(self, *, paths: tuple[str, ...]) -> None:
        unique = set(paths)
        ordered = list(unique)
        ordered.sort()
        self._paths = tuple(ordered)
        self._selected.clear()
        for path in self._paths:
            self._selected.addItem(path)

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.setLayout(layout)
        layout.addLayout(self._mode_row())
        self._topic_panel = self._topic_panel_widget()
        layout.addWidget(self._topic_panel)
        self._videos_panel = self._videos_panel_widget()
        layout.addWidget(self._videos_panel)

    def _mode_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self._mode_topic = QRadioButton("Topic")
        self._mode_topic.setObjectName("mode_topic")
        self._mode_topic.setChecked(True)
        self._mode_videos = QRadioButton("Specific videos")
        self._mode_videos.setObjectName("mode_videos")
        self._mode_topic.toggled.connect(self._show_mode)
        self._mode_videos.toggled.connect(self._show_mode)
        preview = self._button(text="Preview files", name="preview_files", slot=self._preview)
        row.addWidget(self._mode_topic)
        row.addWidget(self._mode_videos)
        row.addStretch()
        row.addWidget(preview)
        return row

    def _topic_panel_widget(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("topic_panel")
        panel_layout = QVBoxLayout()
        panel.setLayout(panel_layout)
        self._topic = QComboBox()
        self._topic.setObjectName("topic_combo")
        filler = FillTopicCombo()
        filler.call(combo=self._topic, topics=self._topics)
        panel_layout.addWidget(self._topic)
        return panel

    def _videos_panel_widget(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("videos_panel")
        panel_layout = QVBoxLayout()
        panel.setLayout(panel_layout)
        self._selected = QListWidget()
        self._selected.setObjectName("selected_videos")
        self._selected.setFixedHeight(100)
        panel_layout.addWidget(self._selected)
        buttons = QHBoxLayout()
        buttons.addWidget(self._button(text="Add videos...", name="add_videos", slot=self._add_videos))
        buttons.addWidget(self._button(text="Remove", name="remove_video", slot=self._remove_video))
        buttons.addWidget(self._button(text="Clear", name="clear_videos", slot=self._clear_videos))
        panel_layout.addLayout(buttons)
        return panel

    def _button(self, *, text: str, name: str, slot) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName(name)
        button.clicked.connect(slot)
        return button

    def _show_mode(self, _checked: bool = False) -> None:
        videos_mode = self._mode_videos.isChecked()
        self._topic_panel.setVisible(videos_mode is False)
        self._videos_panel.setVisible(videos_mode is True)

    def _add_videos(self) -> None:
        dialog = AddVideosDialog(videos=self._videos, already_selected=self._paths, parent=self)
        accepted = dialog.exec()
        accepted_ok = accepted == QDialog.DialogCode.Accepted
        if accepted_ok is False:
            return
        paths = dialog.selected_paths()
        self.set_video_paths(paths=paths)

    def _remove_video(self) -> None:
        item = self._selected.currentItem()
        if item is None:
            return
        path = item.text()
        kept = []
        for current in self._paths:
            if current != path:
                kept.append(current)
        self.set_video_paths(paths=tuple(kept))

    def _clear_videos(self) -> None:
        self.set_video_paths(paths=())

    def _preview(self) -> None:
        paths = self.preview_paths()
        dialog = VideoPreviewDialog(paths=paths, parent=self)
        dialog.exec()
