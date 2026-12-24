from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_live_choices import FindSongLiveChoices


class FindSongFreshChoices:
    def call(self, *, current, out_time: float, settings, used, cursors, needed: float):
        if len(used) < settings.max_videos:
            return ()
        finder = FindSongAllowedVideos()
        wider = finder.call(
            current=current, videos=settings.videos, different_dates=settings.different_dates,
            same_name=settings.same_name, used=used, max_videos=len(settings.videos),
        )
        live = FindSongLiveChoices()
        return live.call(
            current=current, out_time=out_time, settings=settings, used=used, cursors=cursors,
            needed=needed, videos=wider,
        )
