from video_mashup.value_objects.candidate_pair import CandidatePair


class RankCandidatePairs:
    def call(
        self,
        *,
        pairs: tuple[CandidatePair, ...],
        top_pairs: int,
    ) -> tuple[CandidatePair, ...]:
        ordered = sorted(pairs, key=self._sort_key)
        chosen = ordered[:top_pairs]
        return tuple(chosen)

    def _sort_key(self, pair: CandidatePair) -> tuple:
        cut_count = len(pair.cuts)
        return (
            -cut_count,
            pair.best_distance,
            pair.average_distance,
            pair.path_a,
            pair.path_b,
        )
