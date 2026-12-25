from dataclasses import dataclass


@dataclass(frozen=True)
class MakeRequest:
    topic: str
    folder: str | None
    song_name: str
    orientation: str
    different_dates: bool
    make_anyway: bool
    make_shorter: bool
