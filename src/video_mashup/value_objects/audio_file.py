from dataclasses import dataclass


@dataclass(frozen=True)
class AudioFile:
    path: str
    name: str
    created_at: str
    song_id: int | None = None
