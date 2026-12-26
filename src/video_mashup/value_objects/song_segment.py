from dataclasses import dataclass


@dataclass(frozen=True)
class SongSegment:
    start_seconds: float
    end_seconds: float
    speaking: bool
