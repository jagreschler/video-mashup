from dataclasses import dataclass


@dataclass(frozen=True)
class PlanDefaults:
    target_length: float = 30.0
    min_shot: float = 2.0
    max_shot: float = 5.0
    seamless_min_shot: float = 4.0
    seamless_max_shot: float = 8.0
    max_distance: int = 10
    min_similarity: float = 0.65
    max_videos: int = 8
    min_visual_score: float = 0.55
    export_fps: int = 30
    photo_under: float = 4.0
