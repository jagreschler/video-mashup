from pathlib import Path

from video_mashup.commands.backfill_video_dimensions import BackfillVideoDimensions
from video_mashup.commands.rank_loaded_candidates import RankLoadedCandidates
from video_mashup.commands.write_candidates_report import WriteCandidatesReport
from video_mashup.presenters.render_candidates_report import RenderCandidatesReport
from video_mashup.queries.find_orientation_videos import FindOrientationVideos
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
        orientation: str | None = None,
    ) -> CandidatesResult:
        backfill = BackfillVideoDimensions()
        backfill.call(db_path=db_path)
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
            if group is not None:
                videos, frames = self._in_group(videos=videos, frames=frames, group=group)
            if name is not None:
                videos, frames = self._named(videos=videos, frames=frames, name=name)
            finder = FindOrientationVideos()
            groups = finder.call(videos=videos, orientation=orientation)
            videos = self._flatten(groups=groups)
            ids = []
            for video in videos:
                ids.append(video.id)
            frames = self._frames_for(frames=frames, ids=set(ids))
            loader = FrameEmbeddings(store=store)
            embeddings = loader.load_by_video(video_ids=tuple(ids))
        cache = RefinedCutCache(path=db_path)
        ranker = RankLoadedCandidates()
        ranked = ranker.call(
            groups=groups, frames=frames, embeddings=embeddings, max_distance=max_distance,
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

    def _flatten(self, *, groups) -> tuple:
        videos = []
        for group in groups:
            for video in group:
                videos.append(video)
        return tuple(videos)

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
            stem = Path(video.path).stem
            lowered = stem.lower()
            if needle in lowered:
                chosen.append(video)
                ids.add(video.id)
        return tuple(chosen), self._frames_for(frames=frames, ids=ids)

    def _frames_for(self, *, frames, ids):
        kept = []
        for frame in frames:
            if frame.video_id in ids:
                kept.append(frame)
        return tuple(kept)
