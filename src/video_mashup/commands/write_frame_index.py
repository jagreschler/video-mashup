import json
from pathlib import Path

from video_mashup.value_objects.frame_index import FrameIndex
from video_mashup.value_objects.frame_fingerprint import FrameFingerprint
from video_mashup.value_objects.video_frames import VideoFrames


class WriteFrameIndex:
    def call(self, *, index: FrameIndex, output: str) -> None:
        payload = self._payload(index=index)
        text = json.dumps(payload, indent=2)
        path = Path(output)
        path.write_text(text + "\n")

    def _payload(self, *, index: FrameIndex) -> dict:
        videos = []
        for video in index.videos:
            videos.append(self._video_payload(video=video))
        return {
            "folder": index.folder,
            "sample_fps": index.sample_fps,
            "videos": videos,
        }

    def _video_payload(self, *, video: VideoFrames) -> dict:
        frames = []
        for frame in video.frames:
            frames.append(self._frame_payload(frame=frame))
        return {
            "path": video.path,
            "fps": video.fps,
            "duration": video.duration,
            "frames": frames,
        }

    def _frame_payload(self, *, frame: FrameFingerprint) -> dict:
        return {
            "time": frame.time,
            "fingerprint": frame.fingerprint,
        }
