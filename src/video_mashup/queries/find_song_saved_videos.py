from video_mashup.queries.build_song_pair_key import BuildSongPairKey
from video_mashup.value_objects.cached_video import CachedVideo


class FindSongSavedVideos:
    def call(
        self, *, current: CachedVideo, videos: tuple[CachedVideo, ...], pairs, cursors, needed: float, pair_counts,
    ) -> tuple[CachedVideo, ...]:
        if pairs is None:
            return ()
        by_path = {}
        for video in videos:
            by_path[video.path] = video
        best_for = {}
        for pair in pairs:
            other = self._other(pair=pair, current_path=current.path)
            if other is None or other not in by_path:
                continue
            score = self._score(pair=pair, current_path=current.path, candidate=by_path[other], cursors=cursors, needed=needed)
            if score is None:
                continue
            previous = best_for.get(other)
            if previous is None or score > previous:
                best_for[other] = score
        ranked = []
        for path, score in best_for.items():
            count = self._count(pair_counts=pair_counts, path_a=current.path, path_b=path)
            ranked.append((count, -score, path, by_path[path]))
        ranked.sort()
        chosen = []
        for _count, _score, _path, video in ranked:
            chosen.append(video)
        return tuple(chosen)

    def _count(self, *, pair_counts, path_a: str, path_b: str) -> int:
        if pair_counts is None:
            return 0
        builder = BuildSongPairKey()
        key = builder.call(path_a=path_a, path_b=path_b)
        return pair_counts.get(key, 0)

    def _other(self, *, pair, current_path: str) -> str | None:
        if pair.path_a == current_path:
            return pair.path_b
        if pair.path_b == current_path:
            return pair.path_a
        return None

    def _score(self, *, pair, current_path: str, candidate: CachedVideo, cursors, needed: float):
        floor = 0.0
        if cursors is not None:
            floor = cursors.get(candidate.path, 0.0)
        best = None
        for cut in pair.cuts:
            time = cut.time_b
            if cut.path_b == current_path:
                time = cut.time_a
            if time + 0.0005 < floor:
                continue
            if candidate.duration - time + 0.0005 < needed:
                continue
            similarity = cut.similarity
            if similarity is None:
                continue
            if best is None or similarity > best:
                best = similarity
        return best
