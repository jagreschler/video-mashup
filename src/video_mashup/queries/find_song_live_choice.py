from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.value_objects.song_cut_choice import SongCutChoice


class FindSongLiveChoice:
    def call(self, *, current, out_time: float, settings, used, needed: float, videos=None, pair_counts=None):
        allowed = videos
        if allowed is None:
            finder = FindSongAllowedVideos()
            allowed = finder.call(
                current=current, videos=settings.videos, different_dates=settings.different_dates,
                same_name=settings.same_name, used=used, max_videos=settings.max_videos,
            )
        return self._choice(
            current=current, out_time=out_time, settings=settings, videos=allowed, needed=needed,
            pair_counts=pair_counts,
        )

    def _choice(self, *, current, out_time, settings, videos, needed, pair_counts):
        embedder = FindSongEmbeddingCut()
        if embedder.embedded(video=current, index=settings.embedding_index) is True:
            found = self._embedding_choice(
                embedder=embedder, current=current, out_time=out_time, settings=settings,
                videos=videos, needed=needed, pair_counts=pair_counts,
            )
            if found is not None:
                return found
        return self._hash_choice(
            current=current, out_time=out_time, settings=settings, videos=videos, needed=needed,
            pair_counts=pair_counts,
        )

    def _embedding_choice(self, *, embedder, current, out_time, settings, videos, needed, pair_counts):
        found = embedder.call(
            current=current, out_time=out_time, videos=videos, index=settings.embedding_index,
            min_similarity=settings.min_similarity, needed=needed, near=True, pair_counts=pair_counts,
        )
        if found is None:
            found = embedder.call(
                current=current, out_time=out_time, videos=videos, index=settings.embedding_index,
                min_similarity=settings.min_similarity, needed=needed, near=False, pair_counts=pair_counts,
            )
        if found is None:
            return None
        return SongCutChoice(video=found[0], to_seconds=found[1], distance=found[2])

    def _hash_choice(self, *, current, out_time, settings, videos, needed, pair_counts):
        hasher = FindSongHashCut()
        found = hasher.call(
            current=current, out_time=out_time, videos=videos, grouped=settings.grouped,
            max_distance=settings.max_distance, needed=needed, near=True, pair_counts=pair_counts,
        )
        if found is None:
            found = hasher.call(
                current=current, out_time=out_time, videos=videos, grouped=settings.grouped,
                max_distance=settings.max_distance, needed=needed, near=False, pair_counts=pair_counts,
            )
        if found is None:
            return None
        return SongCutChoice(video=found[0], to_seconds=found[1], distance=found[2])
