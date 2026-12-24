import numpy as np

from video_mashup.queries.find_matched_pairs import FindMatchedPairs
from video_mashup.queries.find_song_shot_uses import FindSongShotUses


class FindSongEmbeddingCut:
    def call(self, *, current, out_time: float, videos, settings, needed: float, shots):
        reader = FindSongShotUses()
        uses = reader.call(
            shots=shots, settings=settings, current_path=current.path, out_time=out_time,
        )
        source_time = uses.source_time
        if source_time is None:
            return None
        index = settings.embedding_index
        source = self._source_vector(index=index, video_id=current.id, time=source_time)
        if source is None:
            return None
        best = None
        min_similarity = settings.min_similarity
        for video in videos:
            entry = index.get(video.id)
            if entry is None:
                continue
            times, matrix = entry
            held = uses.partner(path=current.path, frame_time=source_time, other_path=video.path)
            earlier = uses.earlier(video_path=video.path)
            video_count = uses.cuts_between(path_a=current.path, path_b=video.path)
            room = video.duration - times + 0.0005 >= needed
            if bool(room.any()) is False:
                continue
            scores = matrix[room] @ source
            kept = times[room]
            passed = scores >= min_similarity
            scores = scores[passed]
            kept = kept[passed]
            for offset, score in enumerate(scores):
                landing = float(kept[offset])
                if held is not None and landing != held:
                    continue
                if held is None and uses.taken(
                    path=video.path, frame_time=landing, other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                pair_count = self._pair_count(
                    uses=uses, settings=settings, path_a=current.path, time_a=source_time,
                    path_b=video.path, time_b=landing,
                )
                overlap = uses.overlaps(earlier=earlier, landing=landing, needed=needed)
                candidate = (pair_count, video_count, overlap, -float(score), video.path, landing, video)
                if best is None or candidate[:6] < best[:6]:
                    best = candidate
        if best is None:
            return None
        return best[6], best[5], 0

    def _pair_count(self, *, uses, settings, path_a, time_a, path_b, time_b) -> int:
        song_uses = uses.uses_of(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        pair_uses = settings.pair_uses
        if pair_uses is None:
            return song_uses
        finder = FindMatchedPairs()
        pair = finder._pair(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)
        saved = pair_uses.get(pair)
        if saved is None:
            return song_uses
        return saved + song_uses

    def embedded(self, *, video, settings) -> bool:
        index = settings.embedding_index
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
