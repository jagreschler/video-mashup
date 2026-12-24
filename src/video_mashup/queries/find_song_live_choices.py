from video_mashup.queries.build_song_pair_key import BuildSongPairKey
from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.queries.find_song_saved_videos import FindSongSavedVideos
from video_mashup.value_objects.song_cut_choice import SongCutChoice


class FindSongLiveChoices:
    def call(self, *, current, out_time: float, settings, used, cursors, needed: float, pair_counts, videos=None):
        allowed = videos
        if allowed is None:
            finder = FindSongAllowedVideos()
            allowed = finder.call(
                current=current, videos=settings.videos, different_dates=settings.different_dates,
                same_name=settings.same_name, used=used, max_videos=settings.max_videos,
            )
        saved = FindSongSavedVideos()
        ranked = saved.call(
            current=current, videos=allowed, pairs=settings.pairs, cursors=cursors, needed=needed,
            pair_counts=pair_counts,
        )
        saved_paths = set()
        for video in ranked:
            saved_paths.add(video.path)
        remaining = []
        for video in allowed:
            if video.path not in saved_paths:
                remaining.append(video)
        return self._rank(
            current=current, out_time=out_time, settings=settings, videos=tuple(remaining),
            cursors=cursors, needed=needed, pair_counts=pair_counts,
        )

    def _rank(self, *, current, out_time, settings, videos, cursors, needed, pair_counts):
        embedder = FindSongEmbeddingCut()
        if embedder.embedded(video=current, index=settings.embedding_index) is True:
            near = self._embedding_rank(
                embedder=embedder, current=current, out_time=out_time, settings=settings, videos=videos,
                cursors=cursors, needed=needed, near=True, pair_counts=pair_counts,
            )
            if len(near) > 0:
                return near
            wide = self._embedding_rank(
                embedder=embedder, current=current, out_time=out_time, settings=settings, videos=videos,
                cursors=cursors, needed=needed, near=False, pair_counts=pair_counts,
            )
            if len(wide) > 0:
                return wide
        near_hash = self._hash_rank(
            current=current, out_time=out_time, settings=settings, videos=videos, cursors=cursors,
            needed=needed, near=True, pair_counts=pair_counts,
        )
        if len(near_hash) > 0:
            return near_hash
        return self._hash_rank(
            current=current, out_time=out_time, settings=settings, videos=videos, cursors=cursors,
            needed=needed, near=False, pair_counts=pair_counts,
        )

    def _embedding_rank(self, *, embedder, current, out_time, settings, videos, cursors, needed, near, pair_counts):
        ranked = []
        for video in videos:
            found = embedder.call(
                current=current, out_time=out_time, videos=(video,), index=settings.embedding_index,
                min_similarity=settings.min_similarity, needed=needed, cursors=cursors, near=near,
            )
            if found is None:
                continue
            score = embedder.score(
                index=settings.embedding_index, current=current, out_time=out_time, video=video, time=found[1],
            )
            count = self._count(pair_counts=pair_counts, path_a=current.path, path_b=video.path)
            choice = SongCutChoice(video=video, to_seconds=found[1], distance=0)
            ranked.append((count, -score, video.path, found[1], choice))
        ranked.sort()
        choices = []
        for _count, _score, _path, _time, choice in ranked:
            choices.append(choice)
        return tuple(choices)

    def _hash_rank(self, *, current, out_time, settings, videos, cursors, needed, near, pair_counts):
        hasher = FindSongHashCut()
        ranked = []
        for video in videos:
            found = hasher.call(
                current=current, out_time=out_time, videos=(video,), grouped=settings.grouped,
                max_distance=settings.max_distance, needed=needed, cursors=cursors, near=near,
            )
            if found is None:
                continue
            count = self._count(pair_counts=pair_counts, path_a=current.path, path_b=video.path)
            choice = SongCutChoice(video=video, to_seconds=found[1], distance=found[2])
            ranked.append((count, found[2], video.path, found[1], choice))
        ranked.sort()
        choices = []
        for _count, _distance, _path, _time, choice in ranked:
            choices.append(choice)
        return tuple(choices)

    def _count(self, *, pair_counts, path_a: str, path_b: str) -> int:
        if pair_counts is None:
            return 0
        builder = BuildSongPairKey()
        key = builder.call(path_a=path_a, path_b=path_b)
        return pair_counts.get(key, 0)
