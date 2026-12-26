from pathlib import Path

import cv2


class ReadVideoThumbnail:
    def call(self, *, path: str, width: int = 240) -> bytes | None:
        file_path = Path(path)
        if file_path.is_file() is False:
            return None
        capture = cv2.VideoCapture(path)
        try:
            opened = capture.isOpened()
            if opened is False:
                return None
            frame = self._read_frame(capture=capture)
            if frame is None:
                return None
            thumbnail = self._resize(frame=frame, width=width)
            payload = self._encode(frame=thumbnail)
            return payload
        finally:
            capture.release()

    def _read_frame(self, *, capture: cv2.VideoCapture):
        frame = self._read_at(capture=capture, time=1.0)
        if frame is not None:
            return frame
        fallback = self._read_at(capture=capture, time=0.0)
        return fallback

    def _read_at(self, *, capture: cv2.VideoCapture, time: float):
        milliseconds = time * 1000.0
        capture.set(cv2.CAP_PROP_POS_MSEC, milliseconds)
        ok, frame = capture.read()
        if ok is True:
            return frame
        native_fps = float(capture.get(cv2.CAP_PROP_FPS))
        if native_fps <= 0:
            return None
        frame_index = int(round(time * native_fps))
        capture.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
        ok, frame = capture.read()
        if ok is True:
            return frame
        return None

    def _resize(self, *, frame, width: int):
        height, frame_width = frame.shape[:2]
        if frame_width <= width:
            return frame
        scale = width / frame_width
        new_height = int(height * scale)
        size = (width, new_height)
        resized = cv2.resize(frame, size, interpolation=cv2.INTER_AREA)
        return resized

    def _encode(self, *, frame) -> bytes | None:
        ok, encoded = cv2.imencode(".jpg", frame)
        if ok is False:
            return None
        payload = encoded.tobytes()
        return payload
