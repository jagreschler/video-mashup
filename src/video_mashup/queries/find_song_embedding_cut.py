import numpy as np

from video_mashup.queries.find_song_pair_count import FindSongPairCount


class FindSongEmbeddingCut:
    def call(
        self, *, current, out_time: float, videos, index, min_similarity: float, needed: float, near: bool,
        pair_counts=None,
    ):
        source = self._source_vector(index=index, video_id=current.id, time=out_time)
        if source is None:
            return None
        best = None
        counter = FindSongPairCount()
        for video in videos:
            entry = index.get(video.id)
            if entry is None:
                continue
            times, matrix = entry
            mask = video.duration - times + 0.0005 >= needed
            if near is True:
                mask = mask & (times <= 20.0 + 0.0005)
            if bool(mask.any()) is False:
                continue
            scores = matrix[mask] @ source
            kept = times[mask]
            count = counter.call(pair_counts=pair_counts, path_a=current.path, path_b=video.path)
            for offset, score in enumerate(scores):
                if float(score) < min_similarity:
                    continue
                candidate = (count, -float(score), video.path, float(kept[offset]), video)
                if best is None or candidate[:4] < best[:4]:
                    best = candidate
        if best is None:
            return None
        return best[4], best[3], 0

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
