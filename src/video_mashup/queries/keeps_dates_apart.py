from video_mashup.queries.find_video_date import FindVideoDate


class KeepsDatesApart:
    def call(self, *, videos, different_dates: bool) -> bool:
        if different_dates is False:
            return False
        finder = FindVideoDate()
        found = None
        for video in videos:
            current = finder.call(path=video.path, mtime_ns=video.mtime_ns)
            if found is None:
                found = current
                continue
            same = current == found
            if same is False:
                return True
        return False
