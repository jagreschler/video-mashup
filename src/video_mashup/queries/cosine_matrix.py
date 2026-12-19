import numpy as np


class CosineMatrix:
    def call(self, *, left_blobs: tuple[bytes, ...], right_blobs: tuple[bytes, ...]) -> np.ndarray:
        if len(left_blobs) == 0 or len(right_blobs) == 0:
            return np.zeros((len(left_blobs), len(right_blobs)), dtype=np.float32)
        left = self._matrix(blobs=left_blobs)
        right = self._matrix(blobs=right_blobs)
        scores = left @ right.T
        return scores

    def _matrix(self, *, blobs: tuple[bytes, ...]) -> np.ndarray:
        rows: list[np.ndarray] = []
        for blob in blobs:
            raw = np.frombuffer(blob, dtype=np.float16)
            vector = np.asarray(raw, dtype=np.float32)
            rows.append(vector)
        matrix = np.stack(rows, axis=0)
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        safe = np.maximum(norms, 1e-12)
        normalized = matrix / safe
        return normalized
