import numpy as np

from video_mashup.value_objects.stored_frame import StoredFrame


class ParseFingerprintHashes:
    def call(self, *, frames: list[StoredFrame]) -> np.ndarray:
        values: list[int] = []
        for frame in frames:
            values.append(int(frame.fingerprint, 16))
        return np.array(values, dtype=np.uint64)
