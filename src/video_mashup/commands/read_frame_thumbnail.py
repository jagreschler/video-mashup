import base64
from pathlib import Path

import cv2


class ReadFrameThumbnail:
    def call(self, *, path: str, time: float, width: int = 320) -> str | None:
        file_path = Path(path)
        if file_path.is_file() is False:
            return None
        capture = cv2.VideoCapture(path)
        try:
            if capture.isOpened() is False:
                return None
            frame = self._read_at(capture=capture, time=time)
            if frame is None:
                return None
            thumbnail = self._resize(frame=frame, width=width)
            return self._encode(frame=thumbnail)
        finally:
            capture.release()

    def _read_at(self, *, capture: cv2.VideoCapture, time: float):
        milliseconds = time * 1000.0
        capture.set(cv2.CAP_PROP_POS_MSEC, milliseconds)
        ok, frame = capture.read()
        if ok:
            return frame
        native_fps = float(capture.get(cv2.CAP_PROP_FPS))
        if native_fps <= 0:
            return None
        frame_index = int(round(time * native_fps))
        capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ok, frame = capture.read()
        if ok:
            return frame
        return None

    def _resize(self, *, frame, width: int):
        height, frame_width = frame.shape[:2]
        if frame_width <= width:
            return frame
        scale = width / frame_width
        new_height = int(height * scale)
        size = (width, new_height)
        return cv2.resize(frame, size, interpolation=cv2.INTER_AREA)

    def _encode(self, *, frame) -> str | None:
        ok, encoded = cv2.imencode(".jpg", frame)
        if ok is False:
            return None
        payload = base64.b64encode(encoded.tobytes()).decode("ascii")
        return f"data:image/jpeg;base64,{payload}"
