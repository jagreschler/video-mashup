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
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], min_shot: float,
        max_distance: int, different_dates: bool = False, same_name: bool = False,
    ) -> tuple[CachedVideo, float]:
        found = self.openings(
            videos=videos, frames=frames, min_shot=min_shot, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name,
        )
        if len(found) == 0:
            ordered = sorted(videos, key=self._path_key)
            return ordered[0], 0.0
        return found[0]

    def openings(
        self, *, videos: tuple[CachedVideo, ...], frames: tuple[StoredFrame, ...], min_shot: float,
        max_distance: int, different_dates: bool = False, same_name: bool = False,
    ) -> tuple[tuple[CachedVideo, float], ...]:
        grouper = GroupStoredFrames()
        grouped = grouper.call(frames=frames)
        ranked = self._ranked(
            videos=videos, grouped=grouped, min_shot=min_shot, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name,
        )
        chosen: list[tuple[CachedVideo, float]] = []
        seen: set[tuple[str, float]] = set()
        for item in ranked:
            key = (item[4].path, item[3])
            if key in seen:
                continue
            seen.add(key)
            chosen.append((item[4], item[3]))
            if len(chosen) >= 15:
                break
        return tuple(chosen)

    def _path_key(self, video: CachedVideo) -> str:
        return video.path

    def _ranked(self, *, videos, grouped, min_shot: float, max_distance: int, different_dates: bool, same_name: bool):
        parser = ParseFingerprintHashes()
        hashes = {}
        dates = {}
        date_finder = FindVideoDate()
        namer = FindFilenameTokens()
        for video in videos:
            hashes[video.id] = parser.call(frames=grouped.get(video.id, []))
            if different_dates is True:
                dates[video.id] = date_finder.call(path=video.path, mtime_ns=video.mtime_ns)
        matrix = HammingMatrix()
        found = []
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
                found.extend(self._matches(
                    video_a=video_a, frames_a=frames_a, frames_b=frames_b,
                    distances=distances, max_distance=max_distance, min_shot=min_shot,
                ))
        found.sort(key=self._opening_key)
        return found

    def _opening_key(self, item):
        return item[:4]

    def _matches(self, *, video_a, frames_a, frames_b, distances, max_distance: int, min_shot: float):
        rows, cols = np.nonzero(distances <= max_distance)
        found = []
        for row, col in zip(rows, cols):
            frame_a = frames_a[int(row)]
            distance = int(distances[int(row), int(col)])
            start = self._start(cut_time=frame_a.time, min_shot=min_shot)
            room = video_a.duration - start
            found.append((distance, -room, video_a.path, start, video_a, frame_a.time))
        return found

    def _start(self, *, cut_time: float, min_shot: float) -> float:
        if cut_time < min_shot:
            return 0.0
        start = cut_time - min_shot
        if start < 0:
            return 0.0
        return start
