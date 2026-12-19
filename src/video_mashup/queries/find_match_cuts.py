import numpy as np

from video_mashup.queries.deduplicate_match_cuts import DeduplicateMatchCuts
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.queries.hamming_matrix import HammingMatrix
from video_mashup.queries.parse_fingerprint_hashes import ParseFingerprintHashes
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.stored_frame import StoredFrame


class FindMatchCuts:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        frames: tuple[StoredFrame, ...],
        max_distance: int,
        different_dates: bool = False,
        same_name: bool = False,
    ) -> tuple[CandidatePair, ...]:
        grouper = GroupStoredFrames()
        frames_by_video = grouper.call(frames=frames)
        hashes_by_video = self._hashes(frames_by_video=frames_by_video)
        dates = self._dates(videos=videos, different_dates=different_dates)
        namer = FindFilenameTokens()
        pairs: list[CandidatePair] = []
        for index, video_a in enumerate(videos):
            for video_b in videos[index + 1 :]:
                if different_dates is True and dates[video_a.id] == dates[video_b.id]:
                    continue
                if same_name is True and namer.shares(path_a=video_a.path, path_b=video_b.path) is False:
                    continue
                pair = self._pair(
                    video_a=video_a,
                    video_b=video_b,
                    frames_by_video=frames_by_video,
                    hashes_by_video=hashes_by_video,
                    max_distance=max_distance,
                )
                if pair is None:
                    continue
                pairs.append(pair)
        return tuple(pairs)

    def _hashes(
        self,
        *,
        frames_by_video: dict[int, list[StoredFrame]],
    ) -> dict[int, np.ndarray]:
        parser = ParseFingerprintHashes()
        hashes: dict[int, np.ndarray] = {}
        for video_id, frames in frames_by_video.items():
            hashes[video_id] = parser.call(frames=frames)
        return hashes

    def _dates(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        different_dates: bool,
    ) -> dict[int, str]:
        dates: dict[int, str] = {}
        if different_dates is False:
            return dates
        finder = FindVideoDate()
        for video in videos:
            dates[video.id] = finder.call(path=video.path, mtime_ns=video.mtime_ns)
        return dates

    def _pair(
        self,
        *,
        video_a: CachedVideo,
        video_b: CachedVideo,
        frames_by_video: dict[int, list[StoredFrame]],
        hashes_by_video: dict[int, np.ndarray],
        max_distance: int,
    ) -> CandidatePair | None:
        frames_a = frames_by_video.get(video_a.id, [])
        frames_b = frames_by_video.get(video_b.id, [])
        raw = self._raw_cuts(
            video_a=video_a,
            video_b=video_b,
            frames_a=frames_a,
            frames_b=frames_b,
            hashes_a=hashes_by_video.get(video_a.id),
            hashes_b=hashes_by_video.get(video_b.id),
            max_distance=max_distance,
        )
        if len(raw) == 0:
            return None
        deduper = DeduplicateMatchCuts()
        cuts = deduper.call(cuts=tuple(raw))
        best = cuts[0].distance
        total = 0
        for cut in cuts:
            total = total + cut.distance
            if cut.distance < best:
                best = cut.distance
        average = total / len(cuts)
        return CandidatePair(
            path_a=video_a.path,
            path_b=video_b.path,
            cuts=cuts,
            best_distance=best,
            average_distance=average,
        )

    def _raw_cuts(
        self,
        *,
        video_a: CachedVideo,
        video_b: CachedVideo,
        frames_a: list[StoredFrame],
        frames_b: list[StoredFrame],
        hashes_a: np.ndarray | None,
        hashes_b: np.ndarray | None,
        max_distance: int,
    ) -> list[MatchCut]:
        cuts: list[MatchCut] = []
        if hashes_a is None or hashes_b is None:
            return cuts
        if len(frames_a) == 0 or len(frames_b) == 0:
            return cuts
        matrix = HammingMatrix()
        distances = matrix.call(left=hashes_a, right=hashes_b)
        hits = np.argwhere(distances <= max_distance)
        for hit in hits:
            row = int(hit[0])
            col = int(hit[1])
            frame_a = frames_a[row]
            frame_b = frames_b[col]
            cuts.append(
                MatchCut(
                    path_a=video_a.path,
                    path_b=video_b.path,
                    time_a=frame_a.time,
                    time_b=frame_b.time,
                    distance=int(distances[row, col]),
                ),
            )
        return cuts
