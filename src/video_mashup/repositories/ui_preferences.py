from pathlib import Path

from PySide6.QtCore import QSettings

from video_mashup.queries.parse_photo_under import ParsePhotoUnder
from video_mashup.value_objects.plan_defaults import PlanDefaults

_DEFAULTS = PlanDefaults()


class UiPreferences:
    def __init__(self, *, settings: QSettings | None = None, path: str | None = None) -> None:
        if settings is not None:
            self._settings = settings
            return
        if path is not None:
            self._settings = QSettings(path, QSettings.Format.IniFormat)
            return
        self._settings = QSettings("video-mashup", "video-mashup")

    def photo_folders(self) -> tuple[str, ...]:
        raw = self._settings.value("photo_folders", [])
        if raw is None:
            return ()
        if isinstance(raw, str):
            if raw == "":
                return ()
            return (raw,)
        folders = []
        for item in raw:
            folders.append(str(item))
        return tuple(folders)

    def save_photo_folders(self, *, folders: tuple[str, ...]) -> None:
        stored = list(folders)
        self._settings.setValue("photo_folders", stored)
        self._settings.sync()

    def photo_under_text(self) -> str:
        raw = self._settings.value("photo_under", "")
        default_text = self._default_under_text()
        if raw is None:
            return default_text
        text = str(raw)
        parser = ParsePhotoUnder()
        parsed = parser.call(text=text)
        if parsed is None:
            return default_text
        shown = text.strip()
        return shown

    def save_photo_under(self, *, text: str) -> None:
        self._settings.setValue("photo_under", text)
        self._settings.sync()

    def music_output_folder(self, *, default: str) -> str:
        folder = self._saved_output_folder(key="music_output_folder", default=default)
        return folder

    def save_music_output_folder(self, folder: str) -> None:
        self._settings.setValue("music_output_folder", folder)
        self._settings.sync()

    def seamless_output_folder(self, *, default: str) -> str:
        folder = self._saved_output_folder(key="seamless_output_folder", default=default)
        return folder

    def save_seamless_output_folder(self, folder: str) -> None:
        self._settings.setValue("seamless_output_folder", folder)
        self._settings.sync()

    def _saved_output_folder(self, *, key: str, default: str) -> str:
        raw = self._settings.value(key, "")
        if raw is None:
            return default
        text = str(raw).strip()
        if text == "":
            return default
        folder = Path(text)
        exists = folder.is_dir()
        if exists is False:
            return default
        return text

    def _default_under_text(self) -> str:
        default_text = str(_DEFAULTS.photo_under)
        if default_text.endswith(".0"):
            default_text = default_text[:-2]
        return default_text
