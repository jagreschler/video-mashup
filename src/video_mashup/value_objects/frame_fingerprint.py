from dataclasses import dataclass


@dataclass(frozen=True)
class FrameFingerprint:
    time: float
    fingerprint: str
