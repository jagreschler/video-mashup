import cv2
import numpy as np

from video_mashup.value_objects.frame_features import FrameFeatures


class ExtractFrameFeatures:
    def call(self, *, frame: np.ndarray) -> FrameFeatures:
        small = cv2.resize(frame, (160, 90), interpolation=cv2.INTER_AREA)
        colors = self._colors(frame=small)
        orientations = self._orientations(frame=small)
        layout = self._layout(frame=small)
        return FrameFeatures(colors=colors, orientations=orientations, layout=layout)

    def _colors(self, *, frame: np.ndarray) -> np.ndarray:
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        cells = []
        for row in range(3):
            for col in range(4):
                cell = hsv[row * 30 : row * 30 + 30, col * 40 : col * 40 + 40]
                histogram = cv2.calcHist([cell], [0, 1], None, [8, 8], [0, 180, 0, 256])
                cv2.normalize(histogram, histogram)
                cells.append(histogram)
        return np.stack(cells, axis=0)

    def _orientations(self, *, frame: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        pixels = np.float32(gray)
        grad_x = cv2.Sobel(pixels, cv2.CV_32F, 1, 0, ksize=3)
        grad_y = cv2.Sobel(pixels, cv2.CV_32F, 0, 1, ksize=3)
        magnitude = cv2.magnitude(grad_x, grad_y)
        angle = np.arctan2(grad_y, grad_x)
        angle = np.mod(angle, np.pi)
        cells = []
        for row in range(3):
            for col in range(4):
                cell_mag = magnitude[row * 30 : row * 30 + 30, col * 40 : col * 40 + 40]
                cell_angle = angle[row * 30 : row * 30 + 30, col * 40 : col * 40 + 40]
                cells.append(self._orientation_hist(magnitude=cell_mag, angle=cell_angle))
        return np.stack(cells, axis=0)

    def _orientation_hist(self, *, magnitude: np.ndarray, angle: np.ndarray) -> np.ndarray:
        bins = np.floor(angle / np.pi * 8.0)
        bins = bins.astype(np.int32)
        bins = np.clip(bins, 0, 7)
        flat_bins = bins.reshape(-1)
        flat_mag = magnitude.reshape(-1)
        histogram = np.bincount(flat_bins, weights=flat_mag, minlength=8)
        histogram = np.float32(histogram)
        total = float(np.sum(histogram))
        if total > 0.0:
            histogram = histogram / total
        return histogram

    def _layout(self, *, frame: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        tiny = cv2.resize(gray, (16, 9), interpolation=cv2.INTER_AREA)
        vector = np.float32(tiny)
        vector = vector.reshape(-1)
        vector = vector - float(np.mean(vector))
        norm = float(np.linalg.norm(vector))
        if norm == 0.0:
            return vector
        return vector / norm
