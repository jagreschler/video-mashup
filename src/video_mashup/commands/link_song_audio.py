from pathlib import Path

from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.value_objects.audio_file import AudioFile


class LinkSongAudio:
    def call(self, *, db_path: str, song_id: int, audio_path: str | None, created_at: str) -> None:
        if audio_path is None:
            return
        audio_file = Path(audio_path)
        audio_name = audio_file.stem
        audio = AudioFile(path=audio_path, name=audio_name, created_at=created_at, song_id=song_id)
        audio_library = AudioLibrary(path=db_path)
        audio_library.save(audio=audio)
