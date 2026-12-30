from dataclasses import dataclass

UNGROUPED = "(ungrouped)"


@dataclass(frozen=True)
class CachedVideo:
    id: int
    path: str
    file_size: int
    mtime_ns: int
    fps: float
    duration: float
    sample_fps: float
    group: str | None = None
    width: int | None = None
    height: int | None = None
