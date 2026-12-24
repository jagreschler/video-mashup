from dataclasses import replace

from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.value_objects.seamless_score_group import HIGH_SEAMLESS_SCORE_LIMIT
from video_mashup.value_objects.song_cut_choice import SongCutChoice


class FindSongHighChoice:
    def call(self, *, current, out_time: float, settings, used, needed: float, shots):
        embedder = FindSongEmbeddingCut()
        if embedder.embedded(video=current, settings=settings) is False:
            return None
        high_limit = settings.min_similarity
        if HIGH_SEAMLESS_SCORE_LIMIT > high_limit:
            high_limit = HIGH_SEAMLESS_SCORE_LIMIT
        high_settings = replace(settings, min_similarity=high_limit)
        live = self._choice(
            embedder=embedder, current=current, out_time=out_time, settings=high_settings,
            used=used, needed=needed, shots=shots, max_videos=settings.max_videos,
        )
        if live is not None:
            return live
        if len(used) < settings.max_videos:
            return None
        return self._choice(
            embedder=embedder, current=current, out_time=out_time, settings=high_settings,
            used=used, needed=needed, shots=shots, max_videos=len(settings.videos),
        )

    def _choice(self, *, embedder, current, out_time, settings, used, needed, shots, max_videos: int):
        finder = FindSongAllowedVideos()
        videos = finder.call(
            current=current, videos=settings.videos, different_dates=settings.different_dates,
            same_name=settings.same_name, used=used, max_videos=max_videos,
        )
        found = embedder.call(
            current=current, out_time=out_time, videos=videos, settings=settings,
            needed=needed, shots=shots,
        )
        if found is None:
            return None
        return SongCutChoice(video=found[0], to_seconds=found[1], distance=found[2])
