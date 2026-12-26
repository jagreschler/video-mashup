from dataclasses import dataclass


@dataclass(frozen=True)
class IgnoredXmlVideo:
    video_clip_count: int
    linked_audio_ids: frozenset[str]
