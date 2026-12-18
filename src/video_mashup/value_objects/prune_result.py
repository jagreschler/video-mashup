from dataclasses import dataclass


@dataclass(frozen=True)
class PruneResult:
    removed_videos: int
    removed_frames: int
    kept_videos: int
    db_path: str
