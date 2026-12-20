from pathlib import Path

import cv2


class ReadVideoDimensions:
    def call(self, *, path: str) -> tuple[int, int] | None:
        file_path = Path(path)
        if file_path.is_file() is False:
            return None
        capture = cv2.VideoCapture(path)
        try:
            if capture.isOpened() is False:
                return None
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            meta = float(capture.get(cv2.CAP_PROP_ORIENTATION_META))
            if int(round(meta)) % 180 == 90:
                swapped = width
                width = height
                height = swapped
            if width <= 0 or height <= 0:
                return None
            return width, height
        finally:
            capture.release()
