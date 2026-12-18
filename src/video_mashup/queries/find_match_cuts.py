from video_mashup.queries.deduplicate_match_cuts import DeduplicateMatchCuts
from video_mashup.queries.hamming_distance import HammingDistance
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
    ) -> tuple[CandidatePair, ...]:
        frames_by_video = self._group_frames(frames=frames)
        pairs: list[CandidatePair] = []
        for index, video_a in enumerate(videos):
            for video_b in videos[index + 1 :]:
                pair = self._pair(
                    video_a=video_a,
                    video_b=video_b,
                    frames_by_video=frames_by_video,
                    max_distance=max_distance,
                )
                if pair is None:
                    continue
                pairs.append(pair)
        return tuple(pairs)

    def _group_frames(
        self,
        *,
        frames: tuple[StoredFrame, ...],
    ) -> dict[int, list[StoredFrame]]:
        grouped: dict[int, list[StoredFrame]] = {}
        for frame in frames:
            bucket = grouped.get(frame.video_id)
            if bucket is None:
                grouped[frame.video_id] = [frame]
            else:
                bucket.append(frame)
        return grouped

    def _pair(
        self,
        *,
        video_a: CachedVideo,
        video_b: CachedVideo,
        frames_by_video: dict[int, list[StoredFrame]],
        max_distance: int,
    ) -> CandidatePair | None:
        frames_a = frames_by_video.get(video_a.id, [])
        frames_b = frames_by_video.get(video_b.id, [])
        raw = self._raw_cuts(
            video_a=video_a,
            video_b=video_b,
            frames_a=frames_a,
            frames_b=frames_b,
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
        max_distance: int,
    ) -> list[MatchCut]:
        hasher = HammingDistance()
        cuts: list[MatchCut] = []
        for frame_a in frames_a:
            for frame_b in frames_b:
                distance = hasher.call(
                    left=frame_a.fingerprint,
                    right=frame_b.fingerprint,
                )
                if distance > max_distance:
                    continue
                cuts.append(
                    MatchCut(
                        path_a=video_a.path,
                        path_b=video_b.path,
                        time_a=frame_a.time,
                        time_b=frame_b.time,
                        distance=distance,
                    ),
                )
        return cuts
