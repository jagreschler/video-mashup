from dataclasses import dataclass


@dataclass(frozen=True)
class ScanResult:
    scanned: int
    cached: int
    frames_stored: int
    db_path: str
