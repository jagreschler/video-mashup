from pathlib import Path

from video_mashup.queries.list_song_templates import ListSongTemplates
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.saved_song_template import SavedSongTemplate

_AUDIO_SUFFIXES = {".mp3", ".m4a", ".wav", ".flac", ".aac", ".ogg"}


class FindLinkableSongTemplates:
    def call(self, *, db_path: str, include_linked: bool = False) -> tuple[SavedSongTemplate, ...]:
        lister = ListSongTemplates()
        templates = lister.call(db_path=db_path)
        if include_linked is True:
            return templates
        library = SongLibrary(path=db_path)
        kept = []
        for template in templates:
            song = library.find_by_id(song_id=template.song_id)
            if self._linked(song=song) is False:
                kept.append(template)
        return tuple(kept)

    def _linked(self, *, song) -> bool:
        if song is None:
            return False
        audio_path = song.audio_path
        if audio_path is None:
            return False
        if audio_path == "":
            return False
        suffix = Path(audio_path).suffix.lower()
        if suffix in _AUDIO_SUFFIXES:
            return True
        return False
