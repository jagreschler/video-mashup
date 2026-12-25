from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.rank_candidate_pairs import RankCandidatePairs
from video_mashup.queries.rank_visual_pairs import RankVisualPairs
from video_mashup.value_objects.candidate_pair import CandidatePair


class RankPairVideos:
    def call(
        self, *, videos, frames, embeddings, max_distance: int, top_pairs: int,
        min_similarity: float, different_dates: bool, same_name: bool,
    ) -> tuple[CandidatePair, ...]:
        ids = set()
        for video in videos:
            ids.add(video.id)
        group_frames = self._frames_for(frames=frames, ids=ids)
        embedded = 0
        for video in videos:
            rows = embeddings.get(video.id, ())
            if len(rows) > 0:
                embedded = embedded + 1
        if embedded >= 2:
            finder = FindEmbeddingCuts()
            found = finder.call(
                videos=videos, embeddings=embeddings, min_similarity=min_similarity,
                different_dates=different_dates, same_name=same_name,
            )
            visual = RankVisualPairs()
            return visual.call(pairs=found, top_pairs=top_pairs, top_cuts=6)
        finder = FindMatchCuts()
        found = finder.call(
            videos=videos, frames=group_frames, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name,
        )
        ranker = RankCandidatePairs()
        return ranker.call(pairs=found, top_pairs=top_pairs)

    def _frames_for(self, *, frames, ids):
        kept = []
        for frame in frames:
            included = frame.video_id in ids
            if included is True:
                kept.append(frame)
        return tuple(kept)
