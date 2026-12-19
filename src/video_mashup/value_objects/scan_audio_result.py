from dataclasses import dataclass


@dataclass(frozen=True)
class ScanAudioResult:
    saved: int
    matched: int
    db_path: str
