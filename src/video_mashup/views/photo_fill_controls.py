from PySide6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget

from video_mashup.queries.parse_photo_under import ParsePhotoUnder
from video_mashup.views.photo_folder_list import PhotoFolderList
from video_mashup.views.photo_under_picker import PhotoUnderPicker


class PhotoFillControls(QWidget):
    def __init__(self, *, choose_folder=None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        policy = QSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setSizePolicy(policy)
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        self.setLayout(layout)
        self._folders = PhotoFolderList(choose_folder=choose_folder)
        layout.addWidget(self._folders, 1)
        self._under = PhotoUnderPicker()
        layout.addWidget(self._under)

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
