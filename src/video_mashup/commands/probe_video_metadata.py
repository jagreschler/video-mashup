from pathlib import Path

import cv2

from video_mashup.value_objects.project_shot import ProjectShot
from video_mashup.value_objects.video_metadata import VideoMetadata


class ProbeVideoMetadata:
    def call(
        self,
        *,
        shots: tuple[ProjectShot, ...],
        sequence_fps: int,
    ) -> dict[str, VideoMetadata]:
        max_out: dict[str, float] = {}
        for shot in shots:
            current = max_out.get(shot.video_path, 0.0)
            if shot.out_seconds > current:
                max_out[shot.video_path] = shot.out_seconds
        probed: dict[str, VideoMetadata] = {}
        for path, fallback_duration in max_out.items():
            probed[path] = self._one(
                path=path,
                sequence_fps=sequence_fps,
                fallback_duration=fallback_duration,
            )
        return probed

    def _one(
        self,
        *,
        path: str,
        sequence_fps: int,
        fallback_duration: float,
    ) -> VideoMetadata:
        fallback = VideoMetadata(
            path=path,
            width=1920,
            height=1080,
            fps=float(sequence_fps),
            duration_seconds=fallback_duration,
        )
        file_path = Path(path)
        if file_path.is_file() is False:
            return fallback
        capture = cv2.VideoCapture(path)
        try:
            if capture.isOpened() is False:
                return fallback
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            fps = float(capture.get(cv2.CAP_PROP_FPS))
            frame_count = float(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            if width <= 0 or height <= 0 or fps <= 0:
                return fallback
            duration = frame_count / fps
            if duration <= 0:
                duration = fallback_duration
            return VideoMetadata(
                path=path,
                width=width,
                height=height,
                fps=fps,
                duration_seconds=duration,
            )
        finally:
            capture.release()
