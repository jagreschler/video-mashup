from video_mashup.queries.find_song_shot_uses import FindSongShotUses


class FindSongEmbeddingCut:
    def call(
        self, *, current, out_time: float, videos, library, index, grouped, min_similarity: float, needed: float, shots,
    ):
        reader = FindSongShotUses()
        times_by_path, partners, uses = reader.call(
            shots=shots, videos=library, grouped=grouped, current_path=current.path,
        )
        source_times = times_by_path.get(current.path)
        if source_times is None or len(source_times) == 0:
            return None
        source_time = reader.nearest(times=source_times, moment=out_time)
        source = self._source_vector(index=index, video_id=current.id, time=source_time)
        if source is None:
            return None
        best = None
        for video in videos:
            entry = index.get(video.id)
            if entry is None:
                continue
            times, matrix = entry
            held = reader.partner(
                partners=partners, path=current.path, frame_time=source_time, other_path=video.path,
            )
            earlier = reader.earlier(shots=shots, video_path=video.path)
            for offset, frame_time in enumerate(times):
                landing = float(frame_time)
                if held is not None and landing != held:
                    continue
                if held is None and reader.taken(
                    partners=partners, path=video.path, frame_time=landing,
                    other_path=current.path, source_time=source_time,
                ) is True:
                    continue
                if video.duration - landing + 0.0005 < needed:
                    continue
                score = float(matrix[offset] @ source)
                if score < min_similarity:
                    continue
                pair_count = reader.uses_of(
                    uses=uses, path_a=current.path, time_a=source_time, path_b=video.path, time_b=landing,
                )
                overlap = reader.overlaps(earlier=earlier, landing=landing, needed=needed)
                candidate = (pair_count, overlap, -score, video.path, landing, video)
                if best is None or candidate[:5] < best[:5]:
                    best = candidate
        if best is None:
            return None
        return best[5], best[4], 0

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
