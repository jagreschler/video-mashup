from video_mashup.queries.find_video_date import FindVideoDate


class FindVarietyVideo:
    def call(
        self, *, videos, current, previous, cursors, last_used, used, needed: float,
        different_dates: bool, max_videos: int, prior_videos,
    ):
        if previous is not None:
            swapped = self._swap(previous=previous, cursors=cursors, needed=needed)
            if swapped is not None:
                return swapped
        chosen = self._pick(
            videos=videos, current=current, cursors=cursors, last_used=last_used, used=used,
            needed=needed, different_dates=different_dates, max_videos=max_videos,
            allow_fresh=False, prior_videos=prior_videos,
        )
        if chosen is not None:
            return chosen
        if len(used) < max_videos:
            return None
        return self._pick(
            videos=videos, current=current, cursors=cursors, last_used=last_used, used=used,
            needed=needed, different_dates=different_dates, max_videos=len(videos),
            allow_fresh=True, prior_videos=prior_videos,
        )

    def _swap(self, *, previous, cursors, needed: float):
        cursor = cursors.get(previous.path, 0.0)
        if previous.duration - cursor + 0.0005 < needed:
            return None
        return previous

    def _pick(
        self, *, videos, current, cursors, last_used, used, needed, different_dates, max_videos,
        allow_fresh, prior_videos,
    ):
        best = None
        finder = FindVideoDate()
        current_date = finder.call(path=current.path, mtime_ns=current.mtime_ns)
        for video in videos:
            if video.path == current.path:
                continue
            if allow_fresh is False and len(used) >= max_videos and video.path not in used:
                continue
            if different_dates is True and finder.call(path=video.path, mtime_ns=video.mtime_ns) == current_date:
                continue
            cursor = cursors.get(video.path, 0.0)
            if video.duration - cursor + 0.0005 < needed:
                continue
            rank = (last_used.get(video.path, -1), video.path in prior_videos, video.path)
            if best is None or rank < best[0]:
                best = (rank, video)
        if best is None:
            return None
        return best[1]
