from video_mashup.event_handlers.refresh_song_template_count_handler import RefreshSongTemplateCountHandler
from video_mashup.events.domain_event_bus import DomainEventBus
from video_mashup.events.song_template_created import EVENT_SONG_TEMPLATE_CREATED
from video_mashup.events.song_template_deleted import EVENT_SONG_TEMPLATE_DELETED


class BuildEventBus:
    def call(self) -> DomainEventBus:
        bus = DomainEventBus()
        handler = RefreshSongTemplateCountHandler()
        bus.subscribe(event_name=EVENT_SONG_TEMPLATE_CREATED, handler=handler)
        bus.subscribe(event_name=EVENT_SONG_TEMPLATE_DELETED, handler=handler)
        return bus
