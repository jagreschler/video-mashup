from PySide6.QtWidgets import QApplication, QTabWidget, QVBoxLayout, QWidget

from video_mashup import __version__
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.no_ui_preferences import NoUiPreferences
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
        choose_xml_file=None, preferences=None, choose_photo_folder=None, choose_output_folder=None,
    ) -> None:
        super().__init__()
        if preferences is None:
            preferences = NoUiPreferences()
        self._db_path = db_path
        title = f"Video Mash-up (v{__version__})"
        self.setWindowTitle(title)
        self.setMinimumWidth(520)
        self.setMinimumHeight(640)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        tabs = QTabWidget()
        tabs.setObjectName("workflow_tabs")
        self._status_bar = StatusBar()
        self._music_tab = MusicVideoTab(
            db_path=db_path, choices=choices, output_folder=output_folder, confirm_dialog=confirm_dialog,
            status_bar=self._status_bar, choose_photo_folder=choose_photo_folder,
            choose_output_folder=choose_output_folder, preferences=preferences,
        )
        self._seamless_tab = SeamlessVideoTab(
            db_path=db_path, choices=choices, output_folder=output_folder, confirm_dialog=confirm_dialog,
            status_bar=self._status_bar, choose_output_folder=choose_output_folder,
            preferences=preferences,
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
        height = self._open_height()
        self.resize(520, height)

    def _open_height(self) -> int:
        screen = QApplication.primaryScreen()
        available = 1100
        if screen is not None:
            geometry = screen.availableGeometry()
            available = geometry.height()
        height = min(1100, available)
        return height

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
        self._tools_tab.reload_groups()
