import cv2
import numpy as np

from video_mashup.queries.extract_frame_features import ExtractFrameFeatures
from video_mashup.value_objects.frame_features import FrameFeatures


class ScoreFrameSimilarity:
    def call(self, *, left: np.ndarray, right: np.ndarray) -> float:
        extractor = ExtractFrameFeatures()
        left_features = extractor.call(frame=left)
        right_features = extractor.call(frame=right)
        return self.score_features(left=left_features, right=right_features)

    def score_features(self, *, left: FrameFeatures, right: FrameFeatures) -> float:
        color = self._colors(left=left.colors, right=right.colors)
        angles = self._angles(left=left.orientations, right=right.orientations)
        layout = self._cosine(left=left.layout, right=right.layout)
        product = color * angles * layout
        if product <= 0.0:
            return 0.0
        score = product ** (1.0 / 3.0)
        return self._clamp(value=score)

    def _colors(self, *, left: np.ndarray, right: np.ndarray) -> float:
        product = 1.0
        count = int(left.shape[0])
        for index in range(count):
            cell = self._color(left=left[index], right=right[index])
            if cell <= 0.0:
                return 0.0
            product = product * cell
        return product ** (1.0 / count)

    def _angles(self, *, left: np.ndarray, right: np.ndarray) -> float:
        total = 0.0
        count = int(left.shape[0])
        for index in range(count):
            total = total + self._cosine(left=left[index], right=right[index])
        return total / count

    def _color(self, *, left: np.ndarray, right: np.ndarray) -> float:
        correlation = cv2.compareHist(left, right, cv2.HISTCMP_CORREL)
        return self._clamp(value=float(correlation))

    def _cosine(self, *, left: np.ndarray, right: np.ndarray) -> float:
        left_norm = float(np.linalg.norm(left))
        right_norm = float(np.linalg.norm(right))
        if left_norm == 0.0 and right_norm == 0.0:
            return 1.0
        if left_norm == 0.0 or right_norm == 0.0:
            return 0.0
        cosine = float(np.dot(left, right) / (left_norm * right_norm))
        return self._clamp(value=cosine)

    def _clamp(self, *, value: float) -> float:
        if value < 0.0:
            return 0.0
        if value > 1.0:
            return 1.0
        return value
