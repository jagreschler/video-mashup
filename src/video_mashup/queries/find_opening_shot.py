from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.hamming_distance import HammingDistance
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame


class FindOpeningShot:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
        min_shot: float,
        max_distance: int,
    ) -> tuple[CachedVideo, float]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        best = self._strongest(
            videos=videos,
            grouped=grouped,
            max_distance=max_distance,
        )
        if best is None:
            ordered = sorted(videos, key=self._path_key)
            return ordered[0], 0.0
        video = best[0]
        cut_time = best[1]
        if cut_time < min_shot:
            return video, 0.0
        start = cut_time - min_shot
        if start < 0:
            start = 0.0
        return video, start

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _strongest(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        grouped: dict[int, list[StoredFrame]],
        max_distance: int,
    ):
        hasher = HammingDistance()
        best = None
        for video_a in videos:
            for video_b in videos:
                if video_a.id == video_b.id:
                    continue
                frames_a = grouped.get(video_a.id, [])
                frames_b = grouped.get(video_b.id, [])
                for frame_a in frames_a:
                    for frame_b in frames_b:
                        distance = hasher.call(
                            left=frame_a.fingerprint,
                            right=frame_b.fingerprint,
                        )
                        rank = 1
                        if distance <= max_distance:
                            rank = 0
                        candidate = (
                            rank,
                            distance,
                            video_a.path,
                            frame_a.time,
                            video_b.path,
                            frame_b.time,
                            video_a,
                            frame_a.time,
                        )
                        if best is None or candidate[:6] < best[:6]:
                            best = candidate
        if best is None:
            return None
        return (best[6], best[7])
