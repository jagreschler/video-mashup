from dataclasses import dataclass

from video_mashup.value_objects.song_segment import SongSegment


@dataclass(frozen=True)
class SavedSongTemplate:
    id: int
    song_id: int
    name: str
    source_path: str
    duration_seconds: float
    created_at: str
    cuts: tuple[SongSegment, ...]
