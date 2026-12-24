import numpy as np

from video_mashup.queries.cosine_matrix import CosineMatrix


class BuildEmbeddingIndex:
    def call(self, *, embeddings) -> dict[int, tuple[np.ndarray, np.ndarray]]:
        index: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        decoder = CosineMatrix()
        for video_id, frames in embeddings.items():
            if len(frames) == 0:
                continue
            times = []
            blobs = []
            for time, blob in frames:
                times.append(float(time))
                blobs.append(blob)
            matrix = decoder.decode(blobs=tuple(blobs))
            index[video_id] = (np.asarray(times, dtype=np.float64), matrix)
        return index
