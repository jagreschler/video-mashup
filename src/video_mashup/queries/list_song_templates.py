from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.saved_song_template import SavedSongTemplate


class ListSongTemplates:
    def call(self, *, db_path: str, song_name: str | None = None) -> tuple[SavedSongTemplate, ...]:
        store = SongTemplateStore(path=db_path)
        if song_name is None:
            listed = store.list_all()
            return listed
        library = SongLibrary(path=db_path)
        song_id = library.find_id(name=song_name)
        if song_id is None:
            raise ValueError(f"Song not found: {song_name}")
        listed = store.list_for_song(song_id=song_id)
        return listed
