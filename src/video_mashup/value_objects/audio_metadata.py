from dataclasses import dataclass


@dataclass(frozen=True)
class AudioMetadata:
    title: str
    artist: str
    duration_seconds: float
