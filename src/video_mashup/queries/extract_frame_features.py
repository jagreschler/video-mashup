import cv2
import numpy as np

from video_mashup.value_objects.frame_features import FrameFeatures


class ExtractFrameFeatures:
    def call(self, *, frame: np.ndarray) -> FrameFeatures:
        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        histogram = self._histogram(frame=small)
        edges = self._edges(frame=small)
        return FrameFeatures(histogram=histogram, edges=edges)

    def _histogram(self, *, frame: np.ndarray) -> np.ndarray:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        histogram = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cv2.normalize(histogram, histogram)
        return histogram

    def _edges(self, *, frame: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        pixels = np.float32(gray)
        grad_x = cv2.Sobel(pixels, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(pixels, cv2.CV_32F, 0, 1, ksize=3)
        magnitude = cv2.magnitude(grad_x, grad_y)
        return magnitude.flatten()
