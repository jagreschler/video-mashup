import numpy as np

from video_mashup.queries.find_seamless_score_group import FindSeamlessScoreGroup
from video_mashup.queries.find_song_played_time import FindSongPlayedTime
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
        player = FindSongPlayedTime()
        grouper = FindSeamlessScoreGroup()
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
            earliest = uses.earliest_start(path=video.path)
            for offset, score in enumerate(scores):
                landing = float(kept[offset])
                if landing + 0.0005 < earliest:
                    continue
                if held is not None and landing != held:
                    continue
                if held is None and uses.taken(
                    path=video.path, frame_time=landing, other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                played = player.call(
                    settings=settings, uses=uses, current=current, out_time=out_time,
                    video_b=video, picked_time=landing, needed=needed,
                )
                counted = player.scanned_time(uses=uses, path=video.path, moment=played)
                pair_count = uses.uses_of(
                    path_a=current.path, time_a=source_time, path_b=video.path, time_b=counted,
                )
                overlap = uses.overlaps(earlier=earlier, landing=landing, needed=needed)
                group = grouper.call(score=score)
                footage_skipped = round(landing - earliest, 3)
                candidate = (
                    group, pair_count, footage_skipped, video_count, overlap, -float(score),
                    video.path, landing, video,
                )
                if best is None or candidate[:8] < best[:8]:
                    best = candidate
        if best is None:
            return None
        return best[8], best[7], 0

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
