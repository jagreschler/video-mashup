from video_mashup.queries.find_video_date import FindVideoDate


class HasDifferentDates:
    def call(self, *, videos) -> bool:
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
