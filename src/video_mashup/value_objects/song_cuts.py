from dataclasses import dataclass


@dataclass(frozen=True)
class SongCuts:
    name: str
    source_path: str
    audio_path: str | None
    duration_seconds: float
    cuts: tuple[float, ...]
    created_at: str
    speaking_ranges: tuple[tuple[float, float], ...] = ()
    artist: str = ""
    song_template_count: int = 0
    ignored_video_clips: int = 0
