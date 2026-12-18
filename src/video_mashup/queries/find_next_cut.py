from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.hamming_distance import HammingDistance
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
    ) -> PlannedCut | None:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        window_start = current_in + min_shot
        window_end = current_in + max_shot
        if current.duration < window_end:
            window_end = current.duration
        best = None
        hasher = HammingDistance()
        for frame_a in grouped.get(current.id, []):
            if frame_a.time + 0.0005 < window_start:
                continue
            if frame_a.time - 0.0005 > window_end:
                continue
            shot_duration = frame_a.time - current_in
            remaining_after = remaining - shot_duration
            needed = min_shot
            if remaining_after < min_shot:
                needed = remaining_after
            if needed < 0:
                needed = 0.0
            candidate = self._best_for_frame(
                frame_a=frame_a,
                current=current,
                videos=videos,
                grouped=grouped,
                hasher=hasher,
                max_distance=max_distance,
                needed=needed,
                last_used=last_used,
                best=best,
            )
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

    def _best_for_frame(
        self,
        *,
        frame_a: StoredFrame,
        current: CachedVideo,
        videos: tuple[CachedVideo, ...],
        grouped: dict[int, list[StoredFrame]],
        hasher: HammingDistance,
        max_distance: int,
        needed: float,
        last_used: dict[str, int],
        best,
    ):
        for video_b in videos:
            if video_b.id == current.id:
                continue
            for frame_b in grouped.get(video_b.id, []):
                leftover = video_b.duration - frame_b.time
                if leftover + 0.0005 < needed:
                    continue
                distance = hasher.call(
                    left=frame_a.fingerprint,
                    right=frame_b.fingerprint,
                )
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
        return best
