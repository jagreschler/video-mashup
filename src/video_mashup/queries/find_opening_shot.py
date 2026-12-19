import numpy as np

from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.hamming_matrix import HammingMatrix
from video_mashup.queries.parse_fingerprint_hashes import ParseFingerprintHashes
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
        different_dates: bool = False,
        same_name: bool = False,
    ) -> tuple[CachedVideo, float]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        best = self._strongest(
            videos=videos,
            grouped=grouped,
            max_distance=max_distance,
            different_dates=different_dates,
            same_name=same_name,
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
        different_dates: bool,
        same_name: bool,
    ):
        parser = ParseFingerprintHashes()
        hashes = {}
        dates = {}
        date_finder = FindVideoDate()
        namer = FindFilenameTokens()
        for video in videos:
            hashes[video.id] = parser.call(frames=grouped.get(video.id, []))
            if different_dates is True:
                found = date_finder.call(path=video.path, mtime_ns=video.mtime_ns)
                dates[video.id] = found
        matrix = HammingMatrix()
        best = None
        for video_a in videos:
            frames_a = grouped.get(video_a.id, [])
            hashes_a = hashes[video_a.id]
            for video_b in videos:
                if video_a.id == video_b.id:
                    continue
                if different_dates is True and dates[video_a.id] == dates[video_b.id]:
                    continue
                if same_name is True and namer.shares(path_a=video_a.path, path_b=video_b.path) is False:
                    continue
                frames_b = grouped.get(video_b.id, [])
                hashes_b = hashes[video_b.id]
                if len(frames_a) == 0 or len(frames_b) == 0:
                    continue
                distances = matrix.call(left=hashes_a, right=hashes_b)
                best = self._consider(
                    best=best,
                    video_a=video_a,
                    video_b=video_b,
                    frames_a=frames_a,
                    frames_b=frames_b,
                    distances=distances,
                    max_distance=max_distance,
                )
        if best is None:
            return None
        return (best[6], best[7])

    def _consider(
        self,
        *,
        best,
        video_a: CachedVideo,
        video_b: CachedVideo,
        frames_a: list[StoredFrame],
        frames_b: list[StoredFrame],
        distances,
        max_distance: int,
    ):
        local_min = int(distances.min())
        if best is not None and local_min > best[1]:
            return best
        rows, cols = np.nonzero(distances == local_min)
        for row, col in zip(rows, cols):
            distance = local_min
            rank = 1
            if distance <= max_distance:
                rank = 0
            frame_a = frames_a[int(row)]
            frame_b = frames_b[int(col)]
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
        return best
