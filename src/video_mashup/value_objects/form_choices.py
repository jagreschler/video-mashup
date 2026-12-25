from dataclasses import dataclass


@dataclass(frozen=True)
class FormChoices:
    song_name: str | None = None
    orientation: str = "landscape"
    different_dates: bool = False
