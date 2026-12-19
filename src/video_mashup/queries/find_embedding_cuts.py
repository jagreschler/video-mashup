from video_mashup.queries.cosine_matrix import CosineMatrix
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut


class FindEmbeddingCuts:
    def call(
        self,
        *,
        videos: tuple[CachedVideo, ...],
        embeddings: dict[int, tuple[tuple[float, bytes], ...]],
        min_similarity: float,
        different_dates: bool = False,
    ) -> tuple[CandidatePair, ...]:
        dates = self._dates(videos=videos, different_dates=different_dates)
        pairs: list[CandidatePair] = []
        for index, video_a in enumerate(videos):
            frames_a = embeddings.get(video_a.id, ())
            if len(frames_a) == 0:
                continue
            for video_b in videos[index + 1 :]:
                frames_b = embeddings.get(video_b.id, ())
                if len(frames_b) == 0:
                    continue
                if different_dates is True and dates[video_a.id] == dates[video_b.id]:
                    continue
                pair = self._pair(
                    video_a=video_a,
                    video_b=video_b,
                    frames_a=frames_a,
                    frames_b=frames_b,
                    min_similarity=min_similarity,
                )
                if pair is None:
                    continue
                pairs.append(pair)
        return tuple(pairs)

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
        frames_a: tuple[tuple[float, bytes], ...],
        frames_b: tuple[tuple[float, bytes], ...],
        min_similarity: float,
    ) -> CandidatePair | None:
        left = []
        right = []
        for _time, blob in frames_a:
            left.append(blob)
        for _time, blob in frames_b:
            right.append(blob)
        matrix = CosineMatrix()
        scores = matrix.call(left_blobs=tuple(left), right_blobs=tuple(right))
        raw: list[MatchCut] = []
        rows = int(scores.shape[0])
        cols = int(scores.shape[1])
        for row in range(rows):
            for col in range(cols):
                score = float(scores[row, col])
                if score < min_similarity:
                    continue
                raw.append(
                    MatchCut(
                        path_a=video_a.path,
                        path_b=video_b.path,
                        time_a=frames_a[row][0],
                        time_b=frames_b[col][0],
                        distance=0,
                        similarity=score,
                    ),
                )
        if len(raw) == 0:
            return None
        cuts = self._dedupe(cuts=tuple(raw))
        return CandidatePair(
            path_a=video_a.path,
            path_b=video_b.path,
            cuts=cuts,
            best_distance=0,
            average_distance=0.0,
        )

    def _dedupe(self, *, cuts: tuple[MatchCut, ...]) -> tuple[MatchCut, ...]:
        ordered = sorted(cuts, key=self._cut_key)
        kept: list[MatchCut] = []
        for cut in ordered:
            if self._near_kept(cut=cut, kept=kept) is True:
                continue
            kept.append(cut)
        return tuple(kept)

    def _cut_key(self, cut: MatchCut) -> tuple:
        score = cut.similarity
        if score is None:
            score = -1.0
        return (-score, cut.time_a, cut.time_b)

    def _near_kept(self, *, cut: MatchCut, kept: list[MatchCut]) -> bool:
        for existing in kept:
            close_a = abs(cut.time_a - existing.time_a) < 2.0
            close_b = abs(cut.time_b - existing.time_b) < 2.0
            if close_a is True and close_b is True:
                return True
        return False
