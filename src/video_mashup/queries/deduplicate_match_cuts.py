from video_mashup.value_objects.match_cut import MatchCut


class DeduplicateMatchCuts:
    def call(self, *, cuts: tuple[MatchCut, ...]) -> tuple[MatchCut, ...]:
        ordered = sorted(
            cuts,
            key=lambda cut: (cut.distance, cut.time_a, cut.time_b),
        )
        kept: list[MatchCut] = []
        for cut in ordered:
            if self._near_kept(cut=cut, kept=kept):
                continue
            kept.append(cut)
        return tuple(kept)

    def _near_kept(self, *, cut: MatchCut, kept: list[MatchCut]) -> bool:
        for existing in kept:
            close_a = abs(cut.time_a - existing.time_a) < 2.0
            close_b = abs(cut.time_b - existing.time_b) < 2.0
            if close_a and close_b:
                return True
        return False
