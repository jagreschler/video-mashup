from dataclasses import dataclass

from video_mashup.value_objects.frame_fingerprint import FrameFingerprint


@dataclass(frozen=True)
class VideoFrames:
    path: str
    fps: float
    duration: float
    frames: tuple[FrameFingerprint, ...]
    width: int | None = None
    height: int | None = None
