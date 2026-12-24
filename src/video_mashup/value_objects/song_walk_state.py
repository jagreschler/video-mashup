from dataclasses import dataclass

from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot


@dataclass(frozen=True)
class SongWalkState:
    shots: tuple[MashupShot, ...]
    used: tuple[str, ...]
    cursors: tuple[tuple[str, float], ...]
    current: CachedVideo
    current_in: float
    previous_path: str | None
