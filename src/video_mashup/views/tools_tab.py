from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

from video_mashup.views.import_song_template_section import ImportSongTemplateSection
from video_mashup.views.link_templates_section import LinkTemplatesSection
from video_mashup.views.scan_audio_section import ScanAudioSection
from video_mashup.views.scan_videos_section import ScanVideosSection
from video_mashup.views.status_bar import StatusBar


class ToolsTab(QWidget):
    def __init__(
        self, *, db_path: str, on_songs_changed=None, choose_folder=None, metadata_reader=None,
        choose_xml_file=None, status_bar: StatusBar | None = None, prompt_rename=None,
        confirm_delete=None, on_videos_changed=None, choose_video_folder=None, scan_videos_command=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_songs_changed = on_songs_changed
        self._choose_folder = choose_folder
        self._metadata_reader = metadata_reader
        self._choose_xml_file = choose_xml_file
        self._status_bar = status_bar
        self._prompt_rename = prompt_rename
        self._confirm_delete = confirm_delete
        self._on_videos_changed = on_videos_changed
        self._choose_video_folder = choose_video_folder
        self._scan_videos_command = scan_videos_command
        self._build()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        self.setLayout(layout)
        tabs = QTabWidget()
        tabs.setObjectName("tools_subtabs")
        video_folder = self._choose_video_folder
        if video_folder is None:
            video_folder = self._choose_folder
        self._scan_videos_section = ScanVideosSection(
            db_path=self._db_path, on_videos_changed=self._on_videos_changed,
            choose_folder=video_folder, status_bar=self._status_bar,
            scan_videos_command=self._scan_videos_command,
        )
        self._scan_section = ScanAudioSection(
            db_path=self._db_path, on_songs_changed=self._handle_songs_changed,
            choose_folder=self._choose_folder, metadata_reader=self._metadata_reader,
            status_bar=self._status_bar,
        )
        self._import_section = ImportSongTemplateSection(
            db_path=self._db_path, on_songs_changed=self._handle_songs_changed,
            choose_xml_file=self._choose_xml_file,
        )
        self._link_section = LinkTemplatesSection(
            db_path=self._db_path, on_songs_changed=self._handle_songs_changed,
            prompt_rename=self._prompt_rename, confirm_delete=self._confirm_delete,
        )
        tabs.addTab(self._scan_videos_section, "Scan Videos")
        tabs.addTab(self._scan_section, "Scan Audio")
        tabs.addTab(self._import_section, "Import Template")
        tabs.addTab(self._link_section, "Link Templates")
        layout.addWidget(tabs)

    def reload_songs(self) -> None:
        self._import_section.reload_songs()
        self._link_section.reload_songs()

    def reload_groups(self) -> None:
        self._scan_videos_section.reload_groups()

    def _handle_songs_changed(self) -> None:
        self.reload_songs()
        if self._on_songs_changed is not None:
            self._on_songs_changed()
