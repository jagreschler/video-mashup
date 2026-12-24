import numpy as np

from video_mashup.queries.find_song_shot_uses import FindSongShotUses


class FindSongEmbeddingCut:
    def call(
        self, *, current, out_time: float, videos, library, index, grouped, min_similarity: float, needed: float, shots,
    ):
        reader = FindSongShotUses()
        uses = reader.call(shots=shots, videos=library, grouped=grouped, current_path=current.path)
        source_time = uses.nearest(path=current.path, moment=out_time)
        if source_time is None:
            return None
        source = self._source_vector(index=index, video_id=current.id, time=source_time)
        if source is None:
            return None
        best = None
        for video in videos:
            entry = index.get(video.id)
            if entry is None:
                continue
            times, matrix = entry
            held = uses.partner(path=current.path, frame_time=source_time, other_path=video.path)
            earlier = uses.earlier(video_path=video.path)
            video_count = uses.cuts_between(path_a=current.path, path_b=video.path)
            mask = video.duration - times + 0.0005 >= needed
            if bool(mask.any()) is False:
                continue
            scores = matrix[mask] @ source
            kept = times[mask]
            check_taken = held is None and len(uses.partners) > 0
            for offset, score in enumerate(scores):
                landing = float(kept[offset])
                if float(score) < min_similarity:
                    continue
                if held is not None and landing != held:
                    continue
                if check_taken is True and uses.taken(
                    path=video.path, frame_time=landing, other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                pair_count = 0
                if len(uses.uses) > 0:
                    pair_count = uses.uses_of(
                        path_a=current.path, time_a=source_time, path_b=video.path, time_b=landing,
                    )
                overlap = uses.overlaps(earlier=earlier, landing=landing, needed=needed)
                candidate = (pair_count, video_count, overlap, -float(score), video.path, landing, video)
                if best is None or candidate[:6] < best[:6]:
                    best = candidate
        if best is None:
            return None
        return best[6], best[5], 0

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
        chosen = None
        for offset, frame_time in enumerate(times):
            if float(frame_time) == time:
                chosen = offset
        if chosen is None:
            return None
        return matrix[chosen]
