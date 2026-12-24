from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_saved_videos import FindSongSavedVideos
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.queries.hamming_distance import HammingDistance
from video_mashup.value_objects.cached_video import CachedVideo


class FindSongNextCut:
    def call(
        self, *, current: CachedVideo, out_time: float, videos: tuple[CachedVideo, ...], grouped, embeddings,
        max_distance: int, min_similarity: float, different_dates: bool, same_name: bool, used: set[str],
        max_videos: int, needed: float, cursors: dict[str, float] | None = None, index=None,
        pairs=None, previous_path: str | None = None,
    ):
        if index is None:
            builder = BuildEmbeddingIndex()
            raw = embeddings if embeddings is not None else {}
            index = builder.call(embeddings=raw)
        allowed = self._allowed_videos(
            current=current, videos=videos, different_dates=different_dates, same_name=same_name,
            used=used, max_videos=max_videos,
        )
        finder = FindSongEmbeddingCut()
        saved = FindSongSavedVideos()
        ranked = saved.call(
            current=current, videos=allowed, pairs=pairs, cursors=cursors, needed=needed, previous_path=previous_path,
        )
        for video in ranked:
            found = self._one_video(
                finder=finder, current=current, out_time=out_time, video=video, index=index, grouped=grouped,
                max_distance=max_distance, min_similarity=min_similarity, needed=needed, cursors=cursors,
            )
            if found is not None:
                return found
        if finder.embedded(video=current, index=index) is True:
            found = self._embedding_choice(
                finder=finder, current=current, out_time=out_time, videos=allowed, index=index,
                min_similarity=min_similarity, needed=needed, cursors=cursors,
            )
            if found is not None:
                return found
        return self._hash_choice(
            current=current, out_time=out_time, videos=allowed, grouped=grouped, max_distance=max_distance,
            needed=needed, cursors=cursors,
        )

    def _one_video(self, *, finder, current, out_time, video, index, grouped, max_distance, min_similarity, needed, cursors):
        only = (video,)
        if finder.embedded(video=current, index=index) is True:
            found = self._embedding_choice(
                finder=finder, current=current, out_time=out_time, videos=only, index=index,
                min_similarity=min_similarity, needed=needed, cursors=cursors,
            )
            if found is not None:
                return found
        return self._hash_choice(
            current=current, out_time=out_time, videos=only, grouped=grouped, max_distance=max_distance,
            needed=needed, cursors=cursors,
        )

    def _embedding_choice(self, *, finder, current, out_time, videos, index, min_similarity, needed, cursors):
        found = finder.call(
            current=current, out_time=out_time, videos=videos, index=index, min_similarity=min_similarity,
            needed=needed, cursors=cursors, near=True,
        )
        if found is not None:
            return found
        return finder.call(
            current=current, out_time=out_time, videos=videos, index=index, min_similarity=min_similarity,
            needed=needed, cursors=cursors, near=False,
        )

    def _hash_choice(self, *, current, out_time, videos, grouped, max_distance, needed, cursors):
        found = self._hash(
            current=current, out_time=out_time, videos=videos, grouped=grouped, max_distance=max_distance,
            needed=needed, cursors=cursors, near=True,
        )
        if found is not None:
            return found
        return self._hash(
            current=current, out_time=out_time, videos=videos, grouped=grouped, max_distance=max_distance,
            needed=needed, cursors=cursors, near=False,
        )

    def _hash(self, *, current, out_time, videos, grouped, max_distance, needed, cursors, near: bool):
        source = self._nearest_frame(frames=grouped.get(current.id, []), time=out_time)
        if source is None:
            return None
        best = None
        hasher = HammingDistance()
        for video in videos:
            floor = 0.0
            if cursors is not None:
                floor = cursors.get(video.path, 0.0)
            for frame in grouped.get(video.id, []):
                if frame.time + 0.0005 < floor:
                    continue
                if video.duration - frame.time + 0.0005 < needed:
                    continue
                if near is True and frame.time > floor + 20.0 + 0.0005:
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

    def _allowed_videos(self, *, current, videos, different_dates, same_name, used, max_videos):
        chosen = []
        for video in videos:
            if self._allowed(current=current, video=video, different_dates=different_dates, same_name=same_name, used=used, max_videos=max_videos) is True:
                chosen.append(video)
        return tuple(chosen)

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

    def _nearest_frame(self, *, frames, time: float):
        best, best_gap = None, None
        for frame in frames:
            gap = abs(frame.time - time)
            if best is None or gap < best_gap:
                best, best_gap = frame, gap
        return best
