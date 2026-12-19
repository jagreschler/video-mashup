from pathlib import Path

from video_mashup.commands.score_candidate_cuts import ScoreCandidateCuts
from video_mashup.commands.write_candidates_report import WriteCandidatesReport
from video_mashup.presenters.render_candidates_report import RenderCandidatesReport
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.rank_candidate_pairs import RankCandidatePairs
from video_mashup.queries.rank_visual_pairs import RankVisualPairs
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.candidates_result import CandidatesResult


class RankCandidates:
    def call(
        self, *, db_path: str, max_distance: int, top_pairs: int, top_cuts: int, report_path: str,
        different_dates: bool = False, group: str | None = None, min_similarity: float = 0.65,
        visual_score: bool = True, name: str | None = None, same_name: bool = False,
    ) -> CandidatesResult:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
            if group is not None:
                videos, frames = self._in_group(videos=videos, frames=frames, group=group)
            if name is not None:
                videos, frames = self._named(videos=videos, frames=frames, name=name)
            ids = []
            for video in videos:
                ids.append(video.id)
            loader = FrameEmbeddings(store=store)
            embeddings = loader.load_by_video(video_ids=tuple(ids))
        cache = RefinedCutCache(path=db_path)
        ranked = self._rank(
            videos=videos, frames=frames, embeddings=embeddings, max_distance=max_distance,
            top_pairs=top_pairs, top_cuts=top_cuts, min_similarity=min_similarity,
            visual_score=visual_score, different_dates=different_dates, same_name=same_name,
            refined_cuts=cache.load_all(),
        )
        result = CandidatesResult(
            video_count=len(videos), max_distance=max_distance, pairs=ranked, report_path=report_path,
        )
        renderer = RenderCandidatesReport()
        html = renderer.call(result=result, top_cuts=top_cuts, used=self._used(db_path=db_path, pairs=ranked))
        writer = WriteCandidatesReport()
        writer.call(path=report_path, html=html)
        return result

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

    def _used(self, *, db_path: str, pairs: tuple[CandidatePair, ...]) -> dict[tuple[str, str], str]:
        history = MashupHistory(path=db_path)
        found: dict[tuple[str, str], str] = {}
        for pair in pairs:
            saved = history.find_pair(path_a=pair.path_a, path_b=pair.path_b)
            if saved is None:
                continue
            label = saved.project_path
            if saved.xml_path is not None:
                label = saved.xml_path
            found[(pair.path_a, pair.path_b)] = label
        return found

    def _trim_cuts(self, *, pairs: tuple[CandidatePair, ...], pool_cuts: int) -> tuple[CandidatePair, ...]:
        trimmed: list[CandidatePair] = []
        for pair in pairs:
            cuts = pair.cuts[:pool_cuts]
            trimmed.append(
                CandidatePair(
                    path_a=pair.path_a, path_b=pair.path_b, cuts=cuts,
                    best_distance=pair.best_distance, average_distance=pair.average_distance,
                ),
            )
        return tuple(trimmed)

    def _in_group(self, *, videos, frames, group: str):
        chosen = []
        ids = set()
        for video in videos:
            if video.group == group:
                chosen.append(video)
                ids.add(video.id)
        return tuple(chosen), self._frames_for(frames=frames, ids=ids)

    def _named(self, *, videos, frames, name: str):
        needle = name.lower()
        chosen = []
        ids = set()
        for video in videos:
            file_path = Path(video.path)
            stem = file_path.stem
            lowered = stem.lower()
            if needle in lowered:
                chosen.append(video)
                ids.add(video.id)
        return tuple(chosen), self._frames_for(frames=frames, ids=ids)

    def _frames_for(self, *, frames, ids):
        kept = []
        for frame in frames:
            included = frame.video_id in ids
            if included is True:
                kept.append(frame)
        return tuple(kept)
