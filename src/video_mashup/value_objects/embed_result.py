from dataclasses import dataclass


@dataclass(frozen=True)
class EmbedResult:
    videos_embedded: int
    videos_skipped: int
    frames_embedded: int
    already_embedded: int
    videos_copied: int = 0
