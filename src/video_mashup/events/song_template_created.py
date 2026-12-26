from dataclasses import dataclass

EVENT_SONG_TEMPLATE_CREATED = "song_template_created"


@dataclass(frozen=True)
class SongTemplateCreated:
    db_path: str
    song_id: int
    template_name: str
    event_name: str = EVENT_SONG_TEMPLATE_CREATED
