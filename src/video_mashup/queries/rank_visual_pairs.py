from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut


class RankVisualPairs:
    def call(
        self,
        *,
        pairs: tuple[CandidatePair, ...],
        top_pairs: int,
        top_cuts: int,
    ) -> tuple[CandidatePair, ...]:
        rebuilt: list[CandidatePair] = []
        for pair in pairs:
            ranked = self._rank_pair(pair=pair, top_cuts=top_cuts)
            if ranked is None:
                continue
            rebuilt.append(ranked)
        ordered = sorted(rebuilt, key=self._pair_key)
        chosen = ordered[:top_pairs]
        return tuple(chosen)

    def _rank_pair(
        self,
        *,
        pair: CandidatePair,
        top_cuts: int,
    ) -> CandidatePair | None:
        if len(pair.cuts) == 0:
            return None
        ordered = sorted(pair.cuts, key=self._cut_key)
        trimmed = tuple(ordered[:top_cuts])
        best = trimmed[0].distance
        total = 0
        for cut in trimmed:
            total = total + cut.distance
            if cut.distance < best:
                best = cut.distance
        average = total / len(trimmed)
        return CandidatePair(
            path_a=pair.path_a,
            path_b=pair.path_b,
            cuts=trimmed,
            best_distance=best,
            average_distance=average,
        )

    def _cut_key(self, cut: MatchCut) -> tuple:
        score = cut.similarity
        if score is None:
            score = -1.0
        return (-score, cut.distance)

    def _pair_key(self, pair: CandidatePair) -> tuple:
        best_similarity = -1.0
        for cut in pair.cuts:
            if cut.similarity is None:
                continue
            if cut.similarity > best_similarity:
                best_similarity = cut.similarity
        cut_count = len(pair.cuts)
        return (
            -best_similarity,
            -cut_count,
            pair.best_distance,
            pair.path_a,
            pair.path_b,
        )
