from video_mashup.events.domain_event_bus import DomainEventBus
from video_mashup.events.song_template_deleted import SongTemplateDeleted
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.repositories.song_template_store import SongTemplateStore


class DeleteSongTemplate:
    def call(self, *, db_path: str, name: str, event_bus: DomainEventBus | None = None) -> bool:
        store = SongTemplateStore(path=db_path)
        song_id = store.delete(name=name)
        if song_id is None:
            return False
        bus = event_bus
        if bus is None:
            builder = BuildEventBus()
            bus = builder.call()
        event = SongTemplateDeleted(db_path=db_path, song_id=song_id, template_name=name)
        bus.publish(event=event)
        return True
