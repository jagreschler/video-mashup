from PySide6.QtCore import Qt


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


def current_template_text(*, song) -> str:
    if song is None:
        return "Song record not found."
    audio_text = "no audio file"
    if song.audio_path is not None and song.audio_path != "":
        audio_text = song.audio_path
    return f"{song.name} — {audio_text}"
