from dataclasses import dataclass


@dataclass(frozen=True)
class ScanAudioResult:
    saved: int
    songs_created: int
    matched: int
    db_path: str
    skipped: int = 0
