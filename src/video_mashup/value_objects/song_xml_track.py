from dataclasses import dataclass


@dataclass(frozen=True)
class SongXmlTrack:
    number: int
    clip_count: int
    audio_path: str | None
