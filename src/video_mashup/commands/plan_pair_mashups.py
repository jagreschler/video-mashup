from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
from video_mashup.queries.build_pair_plan_path import BuildPairPlanPath
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.find_plan_videos import FindPlanVideos
from video_mashup.queries.keeps_dates_apart import KeepsDatesApart
from video_mashup.queries.rank_candidate_pairs import RankCandidatePairs
from video_mashup.queries.rank_visual_pairs import RankVisualPairs
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.frame_embeddings import FrameEmbeddings
from video_mashup.repositories.mashup_history import MashupHistory
from video_mashup.value_objects.candidate_pair import CandidatePair


class PlanPairMashups:
    def call(
        self, *, db_path: str, pairs_dir: str, video_names: tuple[str, ...], target_length: float,
        min_shot: float, max_shot: float, max_distance: int, top_pairs: int,
        different_dates: bool = False, refine: bool = True, min_similarity: float = 0.65,
        group: str | None = None, name: str | None = None, same_name: bool = False,
        orientation: str | None = None, min_visual_score: float = 0.55,
    ) -> tuple[str, ...]:
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path)
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
            if group is not None:
                videos = self._in_group(videos=videos, group=group)
            if name is not None:
                videos = self._named(videos=videos, name=name)
            finder = FindPlanVideos()
            chosen = finder.call(videos=videos, frames=frames, names=video_names)
            ids = []
            for video in chosen:
                ids.append(video.id)
            loader = FrameEmbeddings(store=store)
            embeddings = loader.load_by_video(video_ids=tuple(ids))
        finder = FindOrientationVideos()
        groups = finder.call(videos=chosen, orientation=orientation)
        pairs = self._rank_groups(
            groups=groups, frames=frames, embeddings=embeddings, max_distance=max_distance,
            top_pairs=top_pairs, min_similarity=min_similarity, different_dates=different_dates,
            same_name=same_name,
        )
        folder = Path(pairs_dir).expanduser()
        folder.mkdir(parents=True, exist_ok=True)
        written: list[str] = []
        used: list[str] = []
        namer = BuildPairPlanPath()
        planner = PlanMashup()
        history = MashupHistory(path=db_path)
        used_combos = history.used_combos()
        for pair in pairs:
            combo_key = history.combo_key(paths=(pair.path_a, pair.path_b))
            if combo_key in used_combos:
                continue
            output_path = namer.call(
                folder=str(folder), path_a=pair.path_a, path_b=pair.path_b, used=tuple(used),
            )
            output_name = Path(output_path).name
            used.append(output_name)
            planner.call(
                db_path=db_path, output_path=output_path, video_names=(pair.path_a, pair.path_b),
                target_length=target_length, min_shot=min_shot, max_shot=max_shot,
                max_distance=max_distance, different_dates=different_dates, refine=refine,
                min_similarity=min_similarity, same_name=same_name, orientation=orientation,
                min_visual_score=min_visual_score, fill_matches=False,
            )
            written.append(output_path)
        return tuple(written)

    def _rank_groups(
        self, *, groups, frames, embeddings, max_distance: int, top_pairs: int,
        min_similarity: float, different_dates: bool, same_name: bool,
    ) -> tuple[CandidatePair, ...]:
        found: list[CandidatePair] = []
        checker = KeepsDatesApart()
        for videos in groups:
            ids = set()
            for video in videos:
                ids.add(video.id)
            keep_dates_apart = checker.call(videos=videos, different_dates=different_dates)
            ranked = self._rank(
                videos=videos, frames=self._frames_for(frames=frames, ids=ids), embeddings=embeddings,
                max_distance=max_distance, top_pairs=top_pairs, min_similarity=min_similarity,
                different_dates=keep_dates_apart, same_name=same_name,
            )
            for pair in ranked:
                found.append(pair)
        visual = RankVisualPairs()
        return visual.call(pairs=tuple(found), top_pairs=top_pairs, top_cuts=6)

    def _rank(
        self, *, videos, frames, embeddings, max_distance: int, top_pairs: int,
        min_similarity: float, different_dates: bool, same_name: bool,
    ) -> tuple[CandidatePair, ...]:
        embedded = 0
        for video in videos:
            if len(embeddings.get(video.id, ())) > 0:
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
            videos=videos, frames=frames, max_distance=max_distance,
            different_dates=different_dates, same_name=same_name,
        )
        ranker = RankCandidatePairs()
        return ranker.call(pairs=found, top_pairs=top_pairs)

    def _in_group(self, *, videos, group: str):
        chosen = []
        for video in videos:
            if video.group == group:
                chosen.append(video)
        return tuple(chosen)

    def _named(self, *, videos, name: str):
        needle = name.lower()
        chosen = []
        for video in videos:
            file_path = Path(video.path)
            stem = file_path.stem
            lowered = stem.lower()
            if needle in lowered:
                chosen.append(video)
        return tuple(chosen)

    def _frames_for(self, *, frames, ids):
        kept = []
        for frame in frames:
            included = frame.video_id in ids
            if included is True:
                kept.append(frame)
        return tuple(kept)
