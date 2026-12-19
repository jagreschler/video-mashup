import numpy as np

from video_mashup.queries.cosine_matrix import CosineMatrix
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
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
        same_name: bool = False,
    ) -> tuple[CandidatePair, ...]:
        dates = self._dates(videos=videos, different_dates=different_dates)
        matrices, times = self._decode(videos=videos, embeddings=embeddings)
        namer = FindFilenameTokens()
        pairs: list[CandidatePair] = []
        for index, video_a in enumerate(videos):
            if video_a.id not in matrices:
                continue
            for video_b in videos[index + 1 :]:
                if video_b.id not in matrices:
                    continue
                if different_dates is True and dates[video_a.id] == dates[video_b.id]:
                    continue
                if same_name is True and namer.shares(path_a=video_a.path, path_b=video_b.path) is False:
                    continue
                pair = self._pair(
                    video_a=video_a,
                    video_b=video_b,
                    matrix_a=matrices[video_a.id],
                    matrix_b=matrices[video_b.id],
                    times_a=times[video_a.id],
                    times_b=times[video_b.id],
                    min_similarity=min_similarity,
                )
                if pair is None:
                    continue
                pairs.append(pair)
        return tuple(pairs)

    def _decode(self, *, videos, embeddings):
        decoder = CosineMatrix()
        matrices = {}
        times = {}
        for video in videos:
            frames = embeddings.get(video.id, ())
            if len(frames) == 0:
                continue
            blobs = []
            video_times = []
            for time, blob in frames:
                blobs.append(blob)
                video_times.append(time)
            matrices[video.id] = decoder.decode(blobs=tuple(blobs))
            times[video.id] = tuple(video_times)
        return matrices, times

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
        matrix_a,
        matrix_b,
        times_a: tuple[float, ...],
        times_b: tuple[float, ...],
        min_similarity: float,
    ) -> CandidatePair | None:
        scores = matrix_a @ matrix_b.T
        row_ids, col_ids = np.nonzero(scores >= min_similarity)
        raw: list[MatchCut] = []
        for row, col in zip(row_ids.tolist(), col_ids.tolist()):
            score = float(scores[row, col])
            raw.append(
                MatchCut(
                    path_a=video_a.path,
                    path_b=video_b.path,
                    time_a=times_a[row],
                    time_b=times_b[col],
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
