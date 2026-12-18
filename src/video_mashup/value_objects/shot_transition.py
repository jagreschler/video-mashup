from dataclasses import dataclass


@dataclass(frozen=True)
class ShotTransition:
    type: str
    distance: int
    from_seconds: float
    to_seconds: float
