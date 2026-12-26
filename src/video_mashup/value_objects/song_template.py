from dataclasses import dataclass

from video_mashup.value_objects.song_segment import SongSegment


@dataclass(frozen=True)
class SongTemplate:
    name: str
    audio_path: str | None
    duration_seconds: float
    segments: tuple[SongSegment, ...]
    ignored_video_clips: int = 0
