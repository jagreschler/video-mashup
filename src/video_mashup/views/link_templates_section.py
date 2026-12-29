from PySide6.QtWidgets import QCheckBox, QLabel, QLineEdit, QListWidget, QPushButton, QVBoxLayout, QWidget

from video_mashup.commands.link_song_template_to_audio import LinkSongTemplateToAudio
from video_mashup.queries.find_audio_matches_for_template import FindAudioMatchesForTemplate
from video_mashup.queries.find_linkable_song_templates import FindLinkableSongTemplates
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.views.link_template_fields import (
    current_template_text, fill_audio_match_list, selected_audio_path, selected_template_name)
from video_mashup.views.section_splitter import SectionSplitter
from video_mashup.views.template_action_buttons import TemplateActionButtons
from video_mashup.views.titled_section import TitledSection


class LinkTemplatesSection(QWidget):
    def __init__(self, *, db_path: str, on_songs_changed=None, prompt_rename=None, confirm_delete=None) -> None:
        super().__init__()
        self._db_path = db_path
        self._on_songs_changed = on_songs_changed
        self._prompt_rename = prompt_rename
        self._confirm_delete = confirm_delete
        self._build()
        self.reload_songs()

    def reload_songs(self, select_name: str | None = None) -> None:
        selected = selected_template_name(templates=self._templates)
        if select_name is not None:
            selected = select_name
        self._templates.blockSignals(True)
        self._templates.clear()
        finder = FindLinkableSongTemplates()
        include_linked = self._show_linked.isChecked()
        templates = finder.call(db_path=self._db_path, include_linked=include_linked)
        restore = -1
        index = 0
        for template in templates:
            self._templates.addItem(template.name)
            if selected is not None and template.name == selected:
                restore = index
            index = index + 1
        self._templates.blockSignals(False)
        if restore >= 0:
            self._templates.setCurrentRow(restore)
        elif self._templates.count() > 0:
            self._templates.setCurrentRow(0)
        else:
            self._refresh_selection()

    def _build(self) -> None:
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(4)
        self.setLayout(layout)
        self._show_linked = QCheckBox("Show already linked")
        self._show_linked.setObjectName("show_linked_templates_checkbox")
        self._show_linked.setChecked(False)
        self._show_linked.toggled.connect(self._on_filter_toggled)
        self._templates = QListWidget()
        self._templates.setObjectName("link_templates_list")
        self._templates.currentRowChanged.connect(self._refresh_selection)
        self._status = QLabel("")
        self._status.setObjectName("link_template_status")
        self._status.setWordWrap(True)
        self._actions = TemplateActionButtons(
            db_path=self._db_path, current_name=self._selected_template_name, set_status=self._status.setText,
            reload_songs=self.reload_songs, on_songs_changed=self._on_songs_changed,
            prompt_rename=self._prompt_rename, confirm_delete=self._confirm_delete,
        )
        self._current = QLabel("")
        self._current.setObjectName("link_template_current")
        self._current.setWordWrap(True)
        templates_section = TitledSection(title="Templates")
        templates_section.add(widget=self._show_linked)
        templates_section.add(widget=self._templates, stretch=1)
        templates_section.add(widget=self._actions)
        templates_section.add(widget=self._current)
        self._search = QLineEdit()
        self._search.setObjectName("link_template_audio_search")
        self._search.setPlaceholderText("Search scanned MP3s...")
        self._search.textChanged.connect(self._refresh_matches)
        self._matches = QListWidget()
        self._matches.setObjectName("link_template_audio_matches")
        audio_section = TitledSection(title="MP3s")
        audio_section.add(widget=self._search)
        audio_section.add(widget=self._matches, stretch=1)
        splitter = SectionSplitter(object_name="link_sections")
        splitter.add(widget=templates_section, stretch=1)
        splitter.add(widget=audio_section, stretch=1)
        layout.addWidget(splitter, 1)
        button = QPushButton("Link Selected MP3")
        button.setObjectName("link_template_button")
        button.clicked.connect(self._link)
        layout.addWidget(button)
        layout.addWidget(self._status)

    def _on_filter_toggled(self, _checked: bool) -> None:
        self.reload_songs()

    def _refresh_selection(self, _row: int = -1) -> None:
        template_name = self._selected_template_name()
        template = None
        if template_name is not None:
            store = SongTemplateStore(path=self._db_path)
            template = store.find(name=template_name)
        if template is None:
            self._current.setText("")
            self._matches.clear()
            return
        library = SongLibrary(path=self._db_path)
        song = library.find_by_id(song_id=template.song_id)
        current_text = current_template_text(song=song)
        self._current.setText(current_text)
        self._refresh_matches()

    def _refresh_matches(self, _text: str = "") -> None:
        template_name = self._selected_template_name()
        self._matches.clear()
        if template_name is None:
            return
        finder = FindAudioMatchesForTemplate()
        raw = self._search.text()
        matches = finder.call(db_path=self._db_path, template_name=template_name, search=raw)
        fill_audio_match_list(matches=self._matches, audio_files=matches)

    def _link(self) -> None:
        template_name = self._selected_template_name()
        audio_path = selected_audio_path(matches=self._matches)
        if template_name is None or audio_path is None:
            self._status.setText("Select a template and an MP3.")
            return
        try:
            link_song_template_to_audio_command = LinkSongTemplateToAudio()
            link_song_template_to_audio_command.call(
                db_path=self._db_path, template_name=template_name, audio_path=audio_path,
            )
        except ValueError as error:
            self._status.setText(str(error))
            return
        item = self._matches.currentItem()
        audio_name = ""
        if item is not None:
            audio_name = item.text()
        self._status.setText(f"Linked {template_name} to {audio_name}.")
        self.reload_songs()
        if self._on_songs_changed is not None:
            self._on_songs_changed()

    def _selected_template_name(self) -> str | None:
        return selected_template_name(templates=self._templates)
