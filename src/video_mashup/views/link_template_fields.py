from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidget, QListWidgetItem

from video_mashup.value_objects.audio_file import AudioFile


def selected_template_name(*, templates) -> str | None:
    item = templates.currentItem()
    if item is None:
        return None
    return item.text()


def selected_audio_path(*, matches) -> str | None:
    item = matches.currentItem()
    if item is None:
        return None
    path = item.data(Qt.ItemDataRole.UserRole)
    if path is None:
        return None
    return str(path)


def fill_audio_match_list(*, matches: QListWidget, audio_files: tuple[AudioFile, ...]) -> None:
    matches.clear()
    for audio in audio_files:
        item = QListWidgetItem(audio.name)
        item.setData(Qt.ItemDataRole.UserRole, audio.path)
        item.setToolTip(audio.path)
        matches.addItem(item)
    if matches.count() > 0:
        matches.setCurrentRow(0)


def current_template_text(*, song) -> str:
    if song is None:
        return "Song record not found."
    audio_text = "no audio file"
    if song.audio_path is not None and song.audio_path != "":
        audio_text = song.audio_path
    return f"{song.name} — {audio_text}"
