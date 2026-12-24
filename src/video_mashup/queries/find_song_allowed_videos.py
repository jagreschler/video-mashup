from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate


class FindSongAllowedVideos:
    def call(self, *, current, videos, different_dates: bool, same_name: bool, used, max_videos: int):
        chosen = []
        for video in videos:
            if self._allowed(
                current=current, video=video, different_dates=different_dates, same_name=same_name,
                used=used, max_videos=max_videos,
            ) is True:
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
