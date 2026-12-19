from video_mashup.commands.write_candidates_report import WriteCandidatesReport
from video_mashup.presenters.render_candidates_report import RenderCandidatesReport
from video_mashup.queries.find_match_cuts import FindMatchCuts
from video_mashup.queries.rank_candidate_pairs import RankCandidatePairs
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.value_objects.candidates_result import CandidatesResult


class RankCandidates:
    def call(
        self,
        *,
        db_path: str,
        max_distance: int,
        top_pairs: int,
        top_cuts: int,
        report_path: str,
        different_dates: bool = False,
        group: str | None = None,
    ) -> CandidatesResult:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
        if group is not None:
            videos, frames = self._in_group(videos=videos, frames=frames, group=group)
        finder = FindMatchCuts()
        found = finder.call(
            videos=videos,
            frames=frames,
            max_distance=max_distance,
            different_dates=different_dates,
        )
        ranker = RankCandidatePairs()
        ranked = ranker.call(pairs=found, top_pairs=top_pairs)
        result = CandidatesResult(
            video_count=len(videos),
            max_distance=max_distance,
            pairs=ranked,
            report_path=report_path,
        )
        renderer = RenderCandidatesReport()
        html = renderer.call(result=result, top_cuts=top_cuts)
        writer = WriteCandidatesReport()
        writer.call(path=report_path, html=html)
        return result

    def _in_group(self, *, videos, frames, group: str):
        chosen = []
        ids = set()
        for video in videos:
            if video.group == group:
                chosen.append(video)
                ids.add(video.id)
        kept = []
        for frame in frames:
            included = frame.video_id in ids
            if included is True:
                kept.append(frame)
        return tuple(chosen), tuple(kept)
