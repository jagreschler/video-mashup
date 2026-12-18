import numpy as np

_POPCOUNT = np.array([value.bit_count() for value in range(65536)], dtype=np.uint8)
_BLOCK = 128


class HammingMatrix:
    def call(self, *, left: np.ndarray, right: np.ndarray) -> np.ndarray:
        rows = int(left.shape[0])
        cols = int(right.shape[0])
        distances = np.zeros((rows, cols), dtype=np.uint8)
        if rows == 0 or cols == 0:
            return distances
        start = 0
        while start < rows:
            end = start + _BLOCK
            if end > rows:
                end = rows
            block = self._block(left=left[start:end], right=right)
            distances[start:end] = block
            start = end
        return distances

    def _block(self, *, left: np.ndarray, right: np.ndarray) -> np.ndarray:
        rows = int(left.shape[0])
        cols = int(right.shape[0])
        xor = left[:, None] ^ right[None, :]
        viewed = xor.view(np.uint16)
        words = viewed.reshape(rows, cols, 4)
        first = _POPCOUNT[words[:, :, 0]]
        second = _POPCOUNT[words[:, :, 1]]
        third = _POPCOUNT[words[:, :, 2]]
        fourth = _POPCOUNT[words[:, :, 3]]
        total = first + second
        total = total + third
        total = total + fourth
        return total
