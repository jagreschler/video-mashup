from dataclasses import dataclass

from video_mashup.value_objects.cached_video import CachedVideo


@dataclass(frozen=True)
class PlannedCut:
    video_b: CachedVideo
    from_seconds: float
    to_seconds: float
    distance: int
    type: str
