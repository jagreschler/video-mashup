from dataclasses import dataclass

from video_mashup.value_objects.shot_transition import ShotTransition


@dataclass(frozen=True)
class MashupShot:
    index: int
    video_path: str
    in_seconds: float
    out_seconds: float
    duration_seconds: float
    transition_out: ShotTransition | None
    recap: bool = False
