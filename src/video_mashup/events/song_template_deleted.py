from dataclasses import dataclass

EVENT_SONG_TEMPLATE_DELETED = "song_template_deleted"


@dataclass(frozen=True)
class SongTemplateDeleted:
    db_path: str
    song_id: int
    template_name: str
    event_name: str = EVENT_SONG_TEMPLATE_DELETED
