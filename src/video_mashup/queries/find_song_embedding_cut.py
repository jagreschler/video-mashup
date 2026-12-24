import numpy as np


class FindSongEmbeddingCut:
    def call(
        self, *, current, out_time: float, videos, index, min_similarity: float, needed: float, cursors, near: bool,
    ):
        source = self._source_vector(index=index, video_id=current.id, time=out_time)
        if source is None:
            return None
        best = None
        for video in videos:
            entry = index.get(video.id)
            if entry is None:
                continue
            times, matrix = entry
            floor = 0.0
            if cursors is not None:
                floor = cursors.get(video.path, 0.0)
            mask = times + 0.0005 >= floor
            mask = mask & (video.duration - times + 0.0005 >= needed)
            if near is True:
                mask = mask & (times <= floor + 20.0 + 0.0005)
            if bool(mask.any()) is False:
                continue
            scores = matrix[mask] @ source
            kept = times[mask]
            for offset, score in enumerate(scores):
                if float(score) < min_similarity:
                    continue
                candidate = (-float(score), video.path, float(kept[offset]), video)
                if best is None or candidate[:3] < best[:3]:
                    best = candidate
        if best is None:
            return None
        return best[3], best[2], 0

    def score(self, *, index, current, out_time: float, video, time: float) -> float:
        source = self._source_vector(index=index, video_id=current.id, time=out_time)
        target = self._source_vector(index=index, video_id=video.id, time=time)
        if source is None or target is None:
            return 0.0
        return float(source @ target)

    def embedded(self, *, video, index) -> bool:
        entry = index.get(video.id)
        if entry is None:
            return False
        return len(entry[0]) > 0

    def _source_vector(self, *, index, video_id: int, time: float):
        entry = index.get(video_id)
        if entry is None:
            return None
        times, matrix = entry
        if len(times) == 0:
            return None
        best = int(np.argmin(np.abs(times - time)))
        return matrix[best]
