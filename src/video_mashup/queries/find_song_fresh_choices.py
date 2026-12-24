from video_mashup.queries.find_song_allowed_videos import FindSongAllowedVideos
from video_mashup.queries.find_song_live_choices import FindSongLiveChoices
from video_mashup.queries.find_song_saved_choices import FindSongSavedChoices


class FindSongFreshChoices:
    def call(self, *, current, out_time: float, settings, used, cursors, needed: float, pair_counts):
        if len(used) < settings.max_videos:
            return ()
        finder = FindSongAllowedVideos()
        allowed = finder.call(
            current=current, videos=settings.videos, different_dates=settings.different_dates,
            same_name=settings.same_name, used=used, max_videos=settings.max_videos,
        )
        wider = finder.call(
            current=current, videos=settings.videos, different_dates=settings.different_dates,
            same_name=settings.same_name, used=used, max_videos=len(settings.videos),
        )
        seen = set()
        for video in allowed:
            seen.add(video.path)
        fresh = []
        for video in wider:
            if video.path not in seen:
                fresh.append(video)
        saved = FindSongSavedChoices()
        saved_choices = saved.call(
            current=current, out_time=out_time, settings=settings, used=used, cursors=cursors,
            needed=needed, pair_counts=pair_counts, videos=tuple(fresh),
        )
        live = FindSongLiveChoices()
        live_choices = live.call(
            current=current, out_time=out_time, settings=settings, used=used, cursors=cursors,
            needed=needed, pair_counts=pair_counts, videos=tuple(fresh),
        )
        choices = []
        for choice in saved_choices:
            choices.append(choice)
        for choice in live_choices:
            choices.append(choice)
        return tuple(choices)
