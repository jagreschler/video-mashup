from dataclasses import dataclass

from video_mashup.value_objects.cached_video import CachedVideo


@dataclass(frozen=True)
class SongCutChoice:
    video: CachedVideo
    to_seconds: float
    distance: int
