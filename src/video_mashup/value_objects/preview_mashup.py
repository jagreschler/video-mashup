from dataclasses import dataclass

from video_mashup.value_objects.preview_clip import PreviewClip


@dataclass(frozen=True)
class PreviewMashup:
    name: str
    xml_name: str
    song_name: str | None
    clip_count: int
    duration_seconds: float
    video_names: tuple[str, ...]
    clips: tuple[PreviewClip, ...]
