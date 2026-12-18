import cv2
import numpy as np


class ComputeFrameHash:
    def call(self, *, frame: np.ndarray) -> str:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        resized = cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA)
        pixels = np.float32(resized)
        frequency = cv2.dct(pixels)
        low = frequency[:8, :8]
        median = float(np.median(low))
        bits = low > median
        value = 0
        for bit in bits.flatten():
            value = value << 1
            if bit:
                value = value | 1
        return f"{value:016x}"
