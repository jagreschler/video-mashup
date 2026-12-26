from dataclasses import dataclass


@dataclass(frozen=True)
class AudioFile:
    path: str
    name: str
    created_at: str
    song_id: int | None = None
    file_size: int | None = None
    mtime_ns: int | None = None
