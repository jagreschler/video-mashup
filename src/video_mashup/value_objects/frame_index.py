from dataclasses import dataclass

from video_mashup.value_objects.video_frames import VideoFrames


@dataclass(frozen=True)
class FrameIndex:
    folder: str
    sample_fps: float
    videos: tuple[VideoFrames, ...]
