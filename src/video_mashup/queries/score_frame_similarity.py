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
        color = self._color(left=left.histogram, right=right.histogram)
        edges = self._edges(left=left.edges, right=right.edges)
        score = color * edges
        if score < 0.0:
            return 0.0
        if score > 1.0:
            return 1.0
        return float(score)

    def _color(self, *, left: np.ndarray, right: np.ndarray) -> float:
        correlation = cv2.compareHist(left, right, cv2.HISTCMP_CORREL)
        if correlation < 0.0:
            return 0.0
        if correlation > 1.0:
            return 1.0
        return float(correlation)

    def _edges(self, *, left: np.ndarray, right: np.ndarray) -> float:
        left_norm = float(np.linalg.norm(left))
        right_norm = float(np.linalg.norm(right))
        if left_norm == 0.0 and right_norm == 0.0:
            return 1.0
        if left_norm == 0.0 or right_norm == 0.0:
            return 0.0
        cosine = float(np.dot(left, right) / (left_norm * right_norm))
        if cosine < 0.0:
            return 0.0
        if cosine > 1.0:
            return 1.0
        return cosine
