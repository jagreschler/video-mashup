import numpy as np

from video_mashup.queries.cosine_matrix import CosineMatrix
from video_mashup.queries.find_cached_refined_cut import FindCachedRefinedCut
from video_mashup.queries.find_filename_tokens import FindFilenameTokens
from video_mashup.queries.find_video_date import FindVideoDate
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.refined_cut import RefinedCut


class FindEmbeddingCuts:
    def call(
        self, *, videos: tuple[CachedVideo, ...], embeddings: dict[int, tuple[tuple[float, bytes], ...]],
        min_similarity: float, different_dates: bool = False, same_name: bool = False, max_cuts: int = 10,
        refined_cuts: dict[tuple[str, str, float, float], RefinedCut] | None = None,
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
                    video_a=video_a, video_b=video_b, matrix_a=matrices[video_a.id], matrix_b=matrices[video_b.id],
                    times_a=times[video_a.id], times_b=times[video_b.id], min_similarity=min_similarity, max_cuts=max_cuts,
                    refined_cuts=refined_cuts,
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

    def _dates(self, *, videos: tuple[CachedVideo, ...], different_dates: bool) -> dict[int, str]:
        dates: dict[int, str] = {}
        if different_dates is False:
            return dates
        finder = FindVideoDate()
        for video in videos:
            dates[video.id] = finder.call(path=video.path, mtime_ns=video.mtime_ns)
        return dates

    def _pair(
        self, *, video_a: CachedVideo, video_b: CachedVideo, matrix_a, matrix_b, times_a: tuple[float, ...],
        times_b: tuple[float, ...], min_similarity: float, max_cuts: int, refined_cuts,
    ) -> CandidatePair | None:
        scores = matrix_a @ matrix_b.T
        if scores.size == 0 or float(scores.max()) < min_similarity:
            return None
        best_cols = np.argmax(scores, axis=1)
        row_ids = np.arange(scores.shape[0])
        best_scores = scores[row_ids, best_cols]
        keep = best_scores >= min_similarity
        row_ids = row_ids[keep]
        best_cols = best_cols[keep]
        best_scores = best_scores[keep]
        order = np.argsort(-best_scores)
        cuts = self._kept(
            video_a=video_a, video_b=video_b, times_a=times_a, times_b=times_b, row_ids=row_ids, best_cols=best_cols,
            best_scores=best_scores, order=order, max_cuts=max_cuts, refined_cuts=refined_cuts,
        )
        if len(cuts) == 0:
            return None
        return CandidatePair(
            path_a=video_a.path, path_b=video_b.path, cuts=cuts, best_distance=0, average_distance=0.0,
        )

    def _kept(
        self, *, video_a, video_b, times_a, times_b, row_ids, best_cols, best_scores, order, max_cuts: int, refined_cuts,
    ) -> tuple[MatchCut, ...]:
        kept: list[MatchCut] = []
        kept_a: list[float] = []
        kept_b: list[float] = []
        for index in order.tolist():
            if len(kept) >= max_cuts:
                break
            time_a = times_a[int(row_ids[index])]
            time_b = times_b[int(best_cols[index])]
            if self._near(time_a=time_a, time_b=time_b, kept_a=kept_a, kept_b=kept_b) is True:
                continue
            kept_a.append(time_a)
            kept_b.append(time_b)
            cosine = float(best_scores[index])
            cached = self._cached(refined_cuts=refined_cuts, path_a=video_a.path, path_b=video_b.path, time_a=time_a, time_b=time_b)
            similarity = cosine
            if cached is not None:
                time_a, time_b, cached_score = cached
                similarity = 0.5 * cosine + 0.5 * cached_score
            kept.append(
                MatchCut(
                    path_a=video_a.path, path_b=video_b.path, time_a=time_a, time_b=time_b, distance=0, similarity=similarity,
                ),
            )
        kept.sort(key=self._score_key)
        return tuple(kept)

    def _score_key(self, cut: MatchCut) -> float:
        if cut.similarity is None:
            return 1.0
        return -cut.similarity

    def _cached(self, *, refined_cuts, path_a: str, path_b: str, time_a: float, time_b: float):
        finder = FindCachedRefinedCut()
        found = finder.call(
            refined_cuts=refined_cuts, path_a=path_a, path_b=path_b, time_a=time_a, time_b=time_b,
        )
        if found is None:
            return None
        if found.path_a == path_a and found.path_b == path_b:
            return found.refined_out, found.refined_in, found.similarity
        return found.refined_in, found.refined_out, found.similarity

    def _near(self, *, time_a: float, time_b: float, kept_a: list[float], kept_b: list[float]) -> bool:
        for index, existing_a in enumerate(kept_a):
            close_a = abs(time_a - existing_a) < 2.0
            close_b = abs(time_b - kept_b[index]) < 2.0
            if close_a is True and close_b is True:
                return True
        return False
