from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.hamming_matrix import HammingMatrix
from video_mashup.queries.parse_fingerprint_hashes import ParseFingerprintHashes
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.planned_cut import PlannedCut
from video_mashup.value_objects.stored_frame import StoredFrame


class FindNextCut:
    def call(
        self,
        *,
        current: CachedVideo,
        current_in: float,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
        min_shot: float,
        max_shot: float,
        max_distance: int,
        remaining: float,
        last_used: dict[str, int],
        different_dates: bool = False,
        same_name: bool = False,
        rejected: tuple[tuple[str, float, float], ...] = (),
    ) -> PlannedCut | None:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        window = self._window(
            frames=grouped.get(current.id, []),
            current=current,
            current_in=current_in,
            min_shot=min_shot,
            max_shot=max_shot,
        )
        targets = self._targets(
            current=current, videos=videos, grouped=grouped, different_dates=different_dates,
            same_name=same_name,
        )
        if len(window) == 0 or len(targets) == 0:
            return None
        parser = ParseFingerprintHashes()
        left = parser.call(frames=window)
        right_frames = [item[1] for item in targets]
        right = parser.call(frames=right_frames)
        matrix = HammingMatrix()
        distances = matrix.call(left=left, right=right)
        best = None
        for row, frame_a in enumerate(window):
            remaining_after = remaining - (frame_a.time - current_in)
            needed = min_shot
            if remaining_after < min_shot:
                needed = remaining_after
            if needed < 0:
                needed = 0.0
            for col, target in enumerate(targets):
                video_b = target[0]
                frame_b = target[1]
                leftover = video_b.duration - frame_b.time
                if leftover + 0.0005 < needed:
                    continue
                key = (video_b.path, frame_a.time, frame_b.time)
                if key in rejected:
                    continue
                distance = int(distances[row, col])
                kind = "fallback"
                rank = 1
                if distance <= max_distance:
                    kind = "match"
                    rank = 0
                used = last_used.get(video_b.path, -1)
                candidate = (
                    rank,
                    distance,
                    used,
                    video_b.path,
                    frame_a.time,
                    frame_b.time,
                    video_b,
                    kind,
                )
                if best is None or candidate[:6] < best[:6]:
                    best = candidate
        if best is None:
            return None
        return PlannedCut(
            video_b=best[6],
            from_seconds=best[4],
            to_seconds=best[5],
            distance=best[1],
            type=best[7],
        )

    def _window(
        self,
        *,
        frames: list[StoredFrame],
        current: CachedVideo,
        current_in: float,
        min_shot: float,
        max_shot: float,
    ) -> list[StoredFrame]:
        window_start = current_in + min_shot
        window_end = current_in + max_shot
        if current.duration < window_end:
            window_end = current.duration
        chosen: list[StoredFrame] = []
        for frame in frames:
            if frame.time + 0.0005 < window_start:
                continue
            if frame.time - 0.0005 > window_end:
                continue
            chosen.append(frame)
        return chosen

    def _targets(
        self,
        *,
        current: CachedVideo,
        videos: tuple[CachedVideo, ...],
        grouped: dict[int, list[StoredFrame]],
        different_dates: bool,
        same_name: bool,
    ) -> list[tuple[CachedVideo, StoredFrame]]:
        targets: list[tuple[CachedVideo, StoredFrame]] = []
        current_date = None
        finder = FindVideoDate()
        namer = FindFilenameTokens()
        if different_dates is True:
            current_date = finder.call(path=current.path, mtime_ns=current.mtime_ns)
        for video_b in videos:
            if video_b.id == current.id:
                continue
            if different_dates is True:
                other_date = finder.call(path=video_b.path, mtime_ns=video_b.mtime_ns)
                if other_date == current_date:
                    continue
            if same_name is True and namer.shares(path_a=current.path, path_b=video_b.path) is False:
                continue
            for frame_b in grouped.get(video_b.id, []):
                targets.append((video_b, frame_b))
        return targets
