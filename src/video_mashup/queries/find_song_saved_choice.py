from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_live_choice import FindSongLiveChoice


class FindSongSavedChoice:
    def call(self, *, current, out_time: float, settings, used, needed: float, shots, pairs):
        finder = FindSongAllowedVideos()
        allowed = finder.call(
            current=current, videos=settings.videos, different_dates=settings.different_dates,
            same_name=settings.same_name, used=used, max_videos=settings.max_videos,
        )
        if pairs is None:
            return None
        saved = self._saved(current=current, allowed=allowed, pairs=pairs)
        if len(saved) == 0:
            return None
        live = FindSongLiveChoice()
        return live.call(
            current=current, out_time=out_time, settings=settings, used=used,
            needed=needed, shots=shots, videos=saved,
        )

    def _saved(self, *, current, allowed, pairs):
        paths = set()
        for pair in pairs:
            other = self._other(pair=pair, current_path=current.path)
            if other is not None:
                paths.add(other)
        chosen = []
        for video in allowed:
            if video.path in paths:
                chosen.append(video)
        return tuple(chosen)

    def _other(self, *, pair, current_path: str):
        if pair.path_a == current_path:
            return pair.path_b
        if pair.path_b == current_path:
            return pair.path_a
        return None
