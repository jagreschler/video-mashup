from dataclasses import dataclass


@dataclass(frozen=True)
class ScannedAudioFolder:
    folder_path: str
    entry_count: int
