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
    ) -> CandidatesResult:
        store = FingerprintStore(path=db_path)
        with store:
            videos = store.list_videos()
            frames = store.list_frames()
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
