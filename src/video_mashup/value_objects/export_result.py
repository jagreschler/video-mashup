from dataclasses import dataclass


@dataclass(frozen=True)
class ExportResult:
    shot_count: int
    duration_seconds: float
    duration_frames: int
    fps: int
    output_path: str
