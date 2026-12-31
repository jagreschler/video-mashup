from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

from video_mashup.queries.parse_photo_under import ParsePhotoUnder
from video_mashup.repositories.no_ui_preferences import NoUiPreferences
from video_mashup.views.photo_folder_list import PhotoFolderList
from video_mashup.views.photo_under_picker import PhotoUnderPicker


class PhotoFillControls(QWidget):
    def __init__(self, *, choose_folder=None, preferences=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._preferences = preferences
        if self._preferences is None:
            self._preferences = NoUiPreferences()
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setSizePolicy(policy)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._folders = PhotoFolderList(choose_folder=choose_folder, on_changed=self._save_folders)
        layout.addWidget(self._folders, 1)
        self._under = PhotoUnderPicker(on_changed=self._save_under)
        layout.addWidget(self._under)
        self._load()

    def folders(self) -> tuple[str, ...]:
        found = self._folders.folders()
        return found

    def checked_under(self, *, warn) -> float | None:
        parser = ParsePhotoUnder()
        text = self._under.text()
        parsed = parser.call(text=text)
        if parsed is None:
            warn("Photos for cuts under must be a number greater than 0.")
            return None
        return parsed

    def _load(self) -> None:
        folders = self._preferences.photo_folders()
        self._folders.set_folders(folders=folders)
        text = self._preferences.photo_under_text()
        if text is None:
            return
        self._under.set_text(text=text)

    def _save_folders(self) -> None:
        folders = self._folders.folders()
        self._preferences.save_photo_folders(folders=folders)

    def _save_under(self) -> None:
        text = self._under.text()
        self._preferences.save_photo_under(text=text)
