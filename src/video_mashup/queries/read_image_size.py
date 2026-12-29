from pathlib import Path

import cv2


class ReadImageSize:
    def call(self, *, path: str) -> tuple[int, int] | None:
        file_path = Path(path)
        if file_path.is_file() is False:
            return None
        image = cv2.imread(path)
        if image is None:
            return None
        height, width = image.shape[:2]
        if width <= 0 or height <= 0:
            return None
        return width, height
