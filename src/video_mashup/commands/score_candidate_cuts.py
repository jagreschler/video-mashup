from pathlib import Path

import cv2

from video_mashup.queries.extract_frame_features import ExtractFrameFeatures
from video_mashup.queries.score_frame_similarity import ScoreFrameSimilarity
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut


class ScoreCandidateCuts:
    def call(
        self,
        *,
        pairs: tuple[CandidatePair, ...],
        min_similarity: float,
    ) -> tuple[CandidatePair, ...]:
        cache: dict[tuple[str, float], object] = {}
        kept: list[CandidatePair] = []
        for pair in pairs:
            scored = self._score_pair(
                pair=pair,
                min_similarity=min_similarity,
                cache=cache,
            )
            if scored is None:
                continue
            kept.append(scored)
        return tuple(kept)

    def _score_pair(
        self,
        *,
        pair: CandidatePair,
        min_similarity: float,
        cache: dict[tuple[str, float], object],
    ) -> CandidatePair | None:
        file_a = Path(pair.path_a)
        file_b = Path(pair.path_b)
        missing_a = file_a.is_file() is False
        missing_b = file_b.is_file() is False
        if missing_a is True or missing_b is True:
            return pair
        cuts: list[MatchCut] = []
        for cut in pair.cuts:
            scored = self._score_cut(cut=cut, cache=cache)
            if scored.similarity is None:
                cuts.append(scored)
                continue
            if scored.similarity < min_similarity:
                continue
            cuts.append(scored)
        if len(cuts) == 0:
            return None
        return self._rebuild(pair=pair, cuts=tuple(cuts))

    def _score_cut(
        self,
        *,
        cut: MatchCut,
        cache: dict[tuple[str, float], object],
    ) -> MatchCut:
        frame_a = self._frame(path=cut.path_a, time=cut.time_a, cache=cache)
        frame_b = self._frame(path=cut.path_b, time=cut.time_b, cache=cache)
        if frame_a is None or frame_b is None:
            return cut
        scorer = ScoreFrameSimilarity()
        similarity = scorer.score_features(left=frame_a, right=frame_b)
        return MatchCut(
            path_a=cut.path_a,
            path_b=cut.path_b,
            time_a=cut.time_a,
            time_b=cut.time_b,
            distance=cut.distance,
            similarity=similarity,
        )

    def _frame(
        self,
        *,
        path: str,
        time: float,
        cache: dict[tuple[str, float], object],
    ):
        key = (path, time)
        if key in cache:
            return cache[key]
        frame = self._read(path=path, time=time)
        if frame is None:
            cache[key] = None
            return None
        extractor = ExtractFrameFeatures()
        features = extractor.call(frame=frame)
        cache[key] = features
        return features

    def _read(self, *, path: str, time: float):
        capture = cv2.VideoCapture(path)
        try:
            if capture.isOpened() is False:
                return None
            milliseconds = time * 1000.0
            capture.set(cv2.CAP_PROP_POS_MSEC, milliseconds)
            ok, frame = capture.read()
            if ok is True:
                return frame
            return None
        finally:
            capture.release()

    def _rebuild(
        self,
        *,
        pair: CandidatePair,
        cuts: tuple[MatchCut, ...],
    ) -> CandidatePair:
        best = cuts[0].distance
        total = 0
        for cut in cuts:
            total = total + cut.distance
            if cut.distance < best:
                best = cut.distance
        average = total / len(cuts)
        return CandidatePair(
            path_a=pair.path_a,
            path_b=pair.path_b,
            cuts=cuts,
            best_distance=best,
            average_distance=average,
        )
