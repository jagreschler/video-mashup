from video_mashup.events.domain_event_bus import DomainEventBus
from video_mashup.events.song_template_created import SongTemplateCreated
from video_mashup.queries.build_song_segments import BuildSongSegments
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts


class SaveSongCutTemplate:
    def call(self, *, db_path: str, song: SongCuts, event_bus: DomainEventBus) -> None:
        library = SongLibrary(path=db_path)
        song_id = library.find_id(name=song.name)
        if song_id is None:
            return
        builder = BuildSongSegments()
        cuts = builder.call(
            cuts=song.cuts, duration_seconds=song.duration_seconds, speaking_ranges=song.speaking_ranges,
        )
        store = SongTemplateStore(path=db_path)
        store.save(
            song_id=song_id, name=song.name, source_path=song.source_path,
            duration_seconds=song.duration_seconds, created_at=song.created_at, cuts=cuts,
        )
        event = SongTemplateCreated(db_path=db_path, song_id=song_id, template_name=song.name)
        event_bus.publish(event=event)
