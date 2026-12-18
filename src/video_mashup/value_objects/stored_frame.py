from dataclasses import dataclass


@dataclass(frozen=True)
class StoredFrame:
    video_id: int
    time: float
    fingerprint: str
