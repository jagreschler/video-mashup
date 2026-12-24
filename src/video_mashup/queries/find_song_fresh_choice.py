from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_live_choice import FindSongLiveChoice


class FindSongFreshChoice:
    def call(self, *, current, out_time: float, settings, used, needed: float, pair_counts=None):
        if len(used) < settings.max_videos:
            return None
        finder = FindSongAllowedVideos()
        wider = finder.call(
            current=current, videos=settings.videos, different_dates=settings.different_dates,
            same_name=settings.same_name, used=used, max_videos=len(settings.videos),
        )
        live = FindSongLiveChoice()
        return live.call(
            current=current, out_time=out_time, settings=settings, used=used,
            needed=needed, videos=wider, pair_counts=pair_counts,
        )
