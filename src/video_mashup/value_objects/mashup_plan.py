from dataclasses import dataclass

from video_mashup.value_objects.mashup_shot import MashupShot


@dataclass(frozen=True)
class MashupPlan:
    target_length_seconds: float
    min_shot_seconds: float
    max_shot_seconds: float
    max_distance: int
    total_duration_seconds: float
    shots: tuple[MashupShot, ...]
    output_path: str
    song_name: str | None = None
    recap_shot_count: int = 0
