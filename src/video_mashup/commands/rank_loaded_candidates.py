from video_mashup.commands.score_candidate_cuts import ScoreCandidateCuts
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.rank_candidate_pairs import RankCandidatePairs
from video_mashup.queries.rank_visual_pairs import RankVisualPairs
from video_mashup.value_objects.candidate_pair import CandidatePair


class RankLoadedCandidates:
    def call(
        self, *, groups, frames, embeddings, max_distance: int, top_pairs: int, top_cuts: int,
        min_similarity: float, visual_score: bool, different_dates: bool, same_name: bool, refined_cuts,
    ) -> tuple[CandidatePair, ...]:
        found: list[CandidatePair] = []
        for videos in groups:
            ranked = self._rank(
                videos=videos, frames=self._frames_for(frames=frames, videos=videos), embeddings=embeddings,
                max_distance=max_distance, top_pairs=top_pairs, top_cuts=top_cuts, min_similarity=min_similarity,
                visual_score=visual_score, different_dates=different_dates, same_name=same_name,
                refined_cuts=refined_cuts,
            )
            for pair in ranked:
                found.append(pair)
        if visual_score is True:
            visual = RankVisualPairs()
            return visual.call(pairs=tuple(found), top_pairs=top_pairs, top_cuts=top_cuts)
        ranker = RankCandidatePairs()
        return ranker.call(pairs=tuple(found), top_pairs=top_pairs)

    def _rank(
        self, *, videos, frames, embeddings, max_distance: int, top_pairs: int, top_cuts: int,
        min_similarity: float, visual_score: bool, different_dates: bool, same_name: bool, refined_cuts,
    ) -> tuple[CandidatePair, ...]:
        embedded = 0
        for video in videos:
            if len(embeddings.get(video.id, ())) > 0:
                embedded = embedded + 1
        if visual_score is True and embedded >= 2:
            finder = FindEmbeddingCuts()
            found = finder.call(
                videos=videos, embeddings=embeddings, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name, refined_cuts=refined_cuts,
            )
            visual = RankVisualPairs()
            return visual.call(pairs=found, top_pairs=top_pairs, top_cuts=top_cuts)
        finder = FindMatchCuts()
        found = finder.call(
            videos=videos, frames=frames, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name,
        )
        ranker = RankCandidatePairs()
        if visual_score is False:
            return ranker.call(pairs=found, top_pairs=top_pairs)
        pool_pairs = top_pairs * 3
        if pool_pairs < 60:
            pool_pairs = 60
        pool_cuts = top_cuts * 2
        if pool_cuts < 12:
            pool_cuts = 12
        hashed = ranker.call(pairs=found, top_pairs=pool_pairs)
        trimmed = self._trim_cuts(pairs=hashed, pool_cuts=pool_cuts)
        scorer = ScoreCandidateCuts()
        scored = scorer.call(pairs=trimmed, min_similarity=min_similarity)
        visual = RankVisualPairs()
        return visual.call(pairs=scored, top_pairs=top_pairs, top_cuts=top_cuts)

    def _trim_cuts(self, *, pairs: tuple[CandidatePair, ...], pool_cuts: int) -> tuple[CandidatePair, ...]:
        trimmed: list[CandidatePair] = []
        for pair in pairs:
            cuts = pair.cuts[:pool_cuts]
            trimmed.append(CandidatePair(
                path_a=pair.path_a, path_b=pair.path_b, cuts=cuts,
                best_distance=pair.best_distance, average_distance=pair.average_distance,
            ))
        return tuple(trimmed)

    def _frames_for(self, *, frames, videos):
        ids = set()
        for video in videos:
            ids.add(video.id)
        kept = []
        for frame in frames:
            if frame.video_id in ids:
                kept.append(frame)
        return tuple(kept)
