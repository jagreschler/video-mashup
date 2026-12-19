from video_mashup.queries.cosine_matrix import CosineMatrix
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.queries.hamming_distance import HammingDistance
from video_mashup.value_objects.cached_video import CachedVideo


class FindSongNextCut:
    def call(
        self, *, current: CachedVideo, out_time: float, videos: tuple[CachedVideo, ...], grouped, embeddings,
        max_distance: int, min_similarity: float, different_dates: bool, same_name: bool, used: set[str],
        max_videos: int, needed: float, cursors: dict[str, float] | None = None,
    ):
        if self._embedded(video=current, embeddings=embeddings) is True:
            found = self._embedding(
                current=current, out_time=out_time, videos=videos, embeddings=embeddings,
                min_similarity=min_similarity, different_dates=different_dates, same_name=same_name,
                used=used, max_videos=max_videos, needed=needed, cursors=cursors,
            )
            if found is not None:
                return found
        return self._hash(
            current=current, out_time=out_time, videos=videos, grouped=grouped, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name, used=used, max_videos=max_videos, needed=needed,
            cursors=cursors,
        )

    def _embedding(
        self, *, current, out_time, videos, embeddings, min_similarity, different_dates, same_name, used, max_videos, needed,
        cursors,
    ):
        source = self._nearest_embedding(frames=embeddings.get(current.id, ()), time=out_time)
        if source is None:
            return None
        best = None
        cosine = CosineMatrix()
        for video in videos:
            if self._allowed(current=current, video=video, different_dates=different_dates, same_name=same_name, used=used, max_videos=max_videos) is False:
                continue
            frames = embeddings.get(video.id, ())
            if len(frames) == 0:
                continue
            blobs = []
            kept = []
            floor = 0.0
            if cursors is not None:
                floor = cursors.get(video.path, 0.0)
            for time, blob in frames:
                if time + 0.0005 < floor:
                    continue
                if video.duration - time + 0.0005 < needed:
                    continue
                blobs.append(blob)
                kept.append(time)
            if len(blobs) == 0:
                continue
            scores = cosine.call(left_blobs=(source[1],), right_blobs=tuple(blobs))
            for index, time in enumerate(kept):
                score = float(scores[0, index])
                if score < min_similarity:
                    continue
                candidate = (-score, video.path, time, video)
                if best is None or candidate[:3] < best[:3]:
                    best = candidate
        if best is None:
            return None
        distance = 0
        return best[3], best[2], distance

    def _hash(
        self, *, current, out_time, videos, grouped, max_distance, different_dates, same_name, used, max_videos, needed,
        cursors,
    ):
        source = self._nearest_frame(frames=grouped.get(current.id, []), time=out_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        for video in videos:
            if self._allowed(current=current, video=video, different_dates=different_dates, same_name=same_name, used=used, max_videos=max_videos) is False:
                continue
            floor = 0.0
            if cursors is not None:
                floor = cursors.get(video.path, 0.0)
            for frame in grouped.get(video.id, []):
                if frame.time + 0.0005 < floor:
                    continue
                if video.duration - frame.time + 0.0005 < needed:
                    continue
                distance = hasher.call(left=source.fingerprint, right=frame.fingerprint)
                if distance > max_distance:
                    continue
                candidate = (distance, video.path, frame.time, video)
                if best is None or candidate[:3] < best[:3]:
                    best = candidate
        if best is None:
            return None
        return best[3], best[2], best[0]

    def _allowed(self, *, current, video, different_dates, same_name, used, max_videos) -> bool:
        if video.path == current.path:
            return False
        if len(used) >= max_videos and video.path not in used:
            return False
        if different_dates is True:
            finder = FindVideoDate()
            left = finder.call(path=current.path, mtime_ns=current.mtime_ns)
            right = finder.call(path=video.path, mtime_ns=video.mtime_ns)
            if left == right:
                return False
        if same_name is True:
            namer = FindFilenameTokens()
            shared = namer.shares(path_a=current.path, path_b=video.path)
            if shared is False:
                return False
        return True

    def _embedded(self, *, video, embeddings) -> bool:
        frames = embeddings.get(video.id, ())
        return len(frames) > 0

    def _nearest_embedding(self, *, frames, time: float):
        best, best_gap = None, None
        for frame in frames:
            gap = abs(frame[0] - time)
            if best is None or gap < best_gap:
                best, best_gap = frame, gap
        return best

    def _nearest_frame(self, *, frames, time: float):
        best, best_gap = None, None
        for frame in frames:
            gap = abs(frame.time - time)
            if best is None or gap < best_gap:
                best, best_gap = frame, gap
        return best
