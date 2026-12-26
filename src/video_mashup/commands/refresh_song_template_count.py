from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore


class RefreshSongTemplateCount:
    def call(self, *, db_path: str, song_id: int) -> int:
        store = SongTemplateStore(path=db_path)
        count = store.count_for_song(song_id=song_id)
        library = SongLibrary(path=db_path)
        library.set_template_count(song_id=song_id, count=count)
        return count
