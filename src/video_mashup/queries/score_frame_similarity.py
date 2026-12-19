import cv2
import numpy as np


class ScoreFrameSimilarity:
    def call(self, *, left: np.ndarray, right: np.ndarray) -> float:
        small_left = cv2.resize(left, (160, 90), interpolation=cv2.INTER_AREA)
        small_right = cv2.resize(right, (160, 90), interpolation=cv2.INTER_AREA)
        color = self._color(left=small_left, right=small_right)
        edges = self._edges(left=small_left, right=small_right)
        score = color * edges
        if score < 0.0:
            return 0.0
        if score > 1.0:
            return 1.0
        return float(score)

    def _color(self, *, left: np.ndarray, right: np.ndarray) -> float:
        hsv_left = cv2.cvtColor(left, cv2.COLOR_BGR2HSV)
        hsv_right = cv2.cvtColor(right, cv2.COLOR_BGR2HSV)
        hist_left = cv2.calcHist([hsv_left], [0, 1], None, [16, 16], [0, 180, 0, 256])
        hist_right = cv2.calcHist([hsv_right], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cv2.normalize(hist_left, hist_left)
        cv2.normalize(hist_right, hist_right)
        correlation = cv2.compareHist(hist_left, hist_right, cv2.HISTCMP_CORREL)
        if correlation < 0.0:
            return 0.0
        if correlation > 1.0:
            return 1.0
        return float(correlation)

    def _edges(self, *, left: np.ndarray, right: np.ndarray) -> float:
        mag_left = self._magnitude(frame=left)
        mag_right = self._magnitude(frame=right)
        left_norm = float(np.linalg.norm(mag_left))
        right_norm = float(np.linalg.norm(mag_right))
        if left_norm == 0.0 and right_norm == 0.0:
            return 1.0
        if left_norm == 0.0 or right_norm == 0.0:
            return 0.0
        cosine = float(np.dot(mag_left, mag_right) / (left_norm * right_norm))
        if cosine < 0.0:
            return 0.0
        if cosine > 1.0:
            return 1.0
        return cosine

    def _magnitude(self, *, frame: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        pixels = np.float32(gray)
        grad_x = cv2.Sobel(pixels, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(pixels, cv2.CV_32F, 0, 1, ksize=3)
        magnitude = cv2.magnitude(grad_x, grad_y)
        return magnitude.flatten()
