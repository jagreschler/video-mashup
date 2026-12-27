from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

from video_mashup import __version__
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.value_objects.ui_choices import UiChoices
from video_mashup.views.confirm_dialog import ConfirmDialog
from video_mashup.views.music_video_tab import MusicVideoTab
from video_mashup.views.seamless_video_tab import SeamlessVideoTab
from video_mashup.views.status_bar import StatusBar
from video_mashup.views.tools_tab import ToolsTab


class MashupWindow(QWidget):
    def __init__(
        self, *, db_path: str, choices: UiChoices, output_folder: str = ".",
        confirm_dialog: ConfirmDialog | None = None, choose_folder=None, metadata_reader=None,
        choose_xml_file=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        title = f"Video Mash-up (v{__version__})"
        self.setWindowTitle(title)
        self.setMinimumWidth(520)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        tabs = QTabWidget()
        tabs.setObjectName("workflow_tabs")
        self._status_bar = StatusBar()
        self._music_tab = MusicVideoTab(
            db_path=db_path, choices=choices, output_folder=output_folder, confirm_dialog=confirm_dialog,
            status_bar=self._status_bar,
        )
        self._seamless_tab = SeamlessVideoTab(
            db_path=db_path, choices=choices, output_folder=output_folder, confirm_dialog=confirm_dialog,
            status_bar=self._status_bar,
        )
        self._tools_tab = ToolsTab(
            db_path=db_path, on_songs_changed=self._songs_changed, on_videos_changed=self._videos_changed,
            choose_folder=choose_folder, metadata_reader=metadata_reader,
            choose_xml_file=choose_xml_file, status_bar=self._status_bar,
        )
        tabs.addTab(self._music_tab, "Music Video")
        tabs.addTab(self._seamless_tab, "Seamless Video")
        tabs.addTab(self._tools_tab, "Tools")
        layout.addWidget(tabs)
        layout.addWidget(self._status_bar)
        hint = self.sizeHint()
        self.resize(520, hint.height())

    def _songs_changed(self) -> None:
        loader = LoadUiChoices()
        fresh = loader.call(db_path=self._db_path)
        self._music_tab.reload_songs(song_groups=fresh.song_groups)
        self._tools_tab.reload_songs()

    def _videos_changed(self) -> None:
        loader = LoadUiChoices()
        fresh = loader.call(db_path=self._db_path)
        groups = []
        for name, _count in fresh.topics:
            groups.append(name)
        chosen = tuple(groups)
        self._music_tab.reload_groups(groups=chosen)
        self._seamless_tab.reload_groups(groups=chosen)
