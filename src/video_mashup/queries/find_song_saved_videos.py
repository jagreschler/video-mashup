from video_mashup.value_objects.cached_video import CachedVideo


class FindSongSavedVideos:
    def call(
        self, *, current: CachedVideo, videos: tuple[CachedVideo, ...], pairs, cursors, needed: float,
        previous_path: str | None,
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
            ranked.append((-score, path, by_path[path]))
        ranked.sort()
        chosen = []
        delayed = []
        for _score, path, video in ranked:
            if previous_path is not None and path == previous_path:
                delayed.append(video)
            else:
                chosen.append(video)
        if len(chosen) == 0:
            return tuple(delayed)
        return tuple(chosen + delayed)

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
