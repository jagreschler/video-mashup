from video_mashup.commands.save_song_cut_template import SaveSongCutTemplate
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts


class BackfillSongTemplates:
    def call(self, *, db_path: str) -> int:
        library = SongLibrary(path=db_path)
        store = SongTemplateStore(path=db_path)
        builder = BuildEventBus()
        bus = builder.call()
        saver = SaveSongCutTemplate()
        songs = library.list_all()
        filled = 0
        for song in songs:
            saved = self._maybe_save(
                library=library, store=store, saver=saver, bus=bus, db_path=db_path, song=song,
            )
            if saved is True:
                filled = filled + 1
        return filled

    def _maybe_save(self, *, library, store, saver, bus, db_path: str, song: SongCuts) -> bool:
        song_id = library.find_id(name=song.name)
        if song_id is None:
            return False
        count = store.count_for_song(song_id=song_id)
        if count > 0:
            return False
        has_cuts = len(song.cuts) > 0
        has_speaking = len(song.speaking_ranges) > 0
        if has_cuts is False and has_speaking is False:
            return False
        saver.call(db_path=db_path, song=song, event_bus=bus)
        return True
