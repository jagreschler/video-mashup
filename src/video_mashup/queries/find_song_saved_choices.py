from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_saved_videos import FindSongSavedVideos
from video_mashup.queries.find_song_video_cut import FindSongVideoCut


class FindSongSavedChoices:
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
        cutter = FindSongVideoCut()
        choices = []
        for video in ranked:
            choice = cutter.call(
                current=current, out_time=out_time, video=video, index=settings.embedding_index,
                grouped=settings.grouped, max_distance=settings.max_distance, min_similarity=settings.min_similarity,
                needed=needed, cursors=cursors,
            )
            if choice is not None:
                choices.append(choice)
        return tuple(choices)
