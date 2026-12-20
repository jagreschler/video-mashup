import cv2

from video_mashup.commands.compute_frame_hash import ComputeFrameHash
from video_mashup.commands.read_video_dimensions import ReadVideoDimensions
from video_mashup.value_objects.frame_fingerprint import FrameFingerprint
from video_mashup.value_objects.video_frames import VideoFrames


class SampleVideoFrames:
    def call(
        self,
        *,
        path: str,
        relative_path: str,
        sample_fps: float,
    ) -> VideoFrames:
        capture = cv2.VideoCapture(path)
        try:
            if capture.isOpened() is False:
                raise RuntimeError(f"Could not open video: {relative_path}")
            native_fps = float(capture.get(cv2.CAP_PROP_FPS))
            frame_count = float(capture.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = self._duration(native_fps=native_fps, frame_count=frame_count)
            frames = self._sample(
                capture=capture,
                native_fps=native_fps,
                sample_fps=sample_fps,
            )
            reader = ReadVideoDimensions()
            dimensions = reader.call(path=path)
            width = None
            height = None
            if dimensions is not None:
                width = dimensions[0]
                height = dimensions[1]
            return VideoFrames(
                path=relative_path,
                fps=native_fps,
                duration=duration,
                frames=tuple(frames),
                width=width,
                height=height,
            )
        finally:
            capture.release()

    def _duration(self, *, native_fps: float, frame_count: float) -> float:
        if native_fps <= 0:
            return 0.0
        if frame_count <= 0:
            return 0.0
        return frame_count / native_fps

    def _sample(
        self,
        *,
        capture: cv2.VideoCapture,
        native_fps: float,
        sample_fps: float,
    ) -> list[FrameFingerprint]:
        hasher = ComputeFrameHash()
        interval = 1.0 / sample_fps
        next_time = 0.0
        frame_index = 0
        sampled: list[FrameFingerprint] = []
        while True:
            ok, frame = capture.read()
            if ok is False:
                break
            time = self._frame_time(
                capture=capture,
                native_fps=native_fps,
                frame_index=frame_index,
            )
            if time + 0.000001 >= next_time:
                fingerprint = hasher.call(frame=frame)
                sampled.append(FrameFingerprint(time=time, fingerprint=fingerprint))
                while next_time <= time + 0.000001:
                    next_time = next_time + interval
            frame_index = frame_index + 1
        return sampled

    def _frame_time(
        self,
        *,
        capture: cv2.VideoCapture,
        native_fps: float,
        frame_index: int,
    ) -> float:
        if native_fps > 0:
            return frame_index / native_fps
        milliseconds = float(capture.get(cv2.CAP_PROP_POS_MSEC))
        return milliseconds / 1000.0
