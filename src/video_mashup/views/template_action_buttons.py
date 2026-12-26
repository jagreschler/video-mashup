from PySide6.QtWidgets import QHBoxLayout, QInputDialog, QMessageBox, QPushButton, QWidget

from video_mashup.commands.delete_song_template import DeleteSongTemplate
from video_mashup.commands.rename_song_template import RenameSongTemplate


class TemplateActionButtons(QWidget):
    def __init__(
        self, *, db_path: str, current_name, set_status, reload_songs, on_songs_changed=None,
        prompt_rename=None, confirm_delete=None,
    ) -> None:
        super().__init__()
        self._db_path = db_path
        self._current_name = current_name
        self._set_status = set_status
        self._reload_songs = reload_songs
        self._on_songs_changed = on_songs_changed
        self._prompt_rename = prompt_rename
        self._confirm_delete = confirm_delete
        self._build()

    def _build(self) -> None:
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.setLayout(layout)
        rename = QPushButton("Rename")
        rename.setObjectName("rename_template_button")
        rename.clicked.connect(self._rename)
        layout.addWidget(rename)
        delete = QPushButton("Delete")
        delete.setObjectName("delete_template_button")
        delete.clicked.connect(self._delete)
        layout.addWidget(delete)

    def _rename(self) -> None:
        old_name = self._current_name()
        if old_name is None:
            self._set_status("Select a template.")
            return
        new_name = self._ask_rename(current_name=old_name)
        if new_name is None:
            return
        try:
            rename_song_template_command = RenameSongTemplate()
            rename_song_template_command.call(
                db_path=self._db_path, old_name=old_name, new_name=new_name,
            )
        except ValueError as error:
            self._set_status(str(error))
            return
        cleaned = new_name.strip()
        self._set_status(f"Renamed {old_name} to {cleaned}.")
        self._reload_songs(cleaned)
        if self._on_songs_changed is not None:
            self._on_songs_changed()

    def _delete(self) -> None:
        template_name = self._current_name()
        if template_name is None:
            self._set_status("Select a template.")
            return
        confirmed = self._ask_delete(template_name=template_name)
        if confirmed is False:
            return
        delete_song_template_command = DeleteSongTemplate()
        delete_song_template_command.call(db_path=self._db_path, name=template_name)
        self._set_status(f"Deleted {template_name}.")
        self._reload_songs()
        if self._on_songs_changed is not None:
            self._on_songs_changed()

    def _ask_rename(self, *, current_name: str) -> str | None:
        if self._prompt_rename is not None:
            prompted = self._prompt_rename(current_name)
            return prompted
        text, accepted = QInputDialog.getText(
            self, "Rename Template", "New template name:", text=current_name,
        )
        if accepted is False:
            return None
        return text

    def _ask_delete(self, *, template_name: str) -> bool:
        if self._confirm_delete is not None:
            confirmed = self._confirm_delete(template_name)
            return confirmed
        answer = QMessageBox.question(
            self, "Delete Template", f"Delete template '{template_name}'?",
        )
        accepted = answer == QMessageBox.StandardButton.Yes
        if accepted is True:
            return True
        return False
