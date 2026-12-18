from dataclasses import dataclass

from video_mashup.value_objects.candidate_pair import CandidatePair


@dataclass(frozen=True)
class CandidatesResult:
    video_count: int
    max_distance: int
    pairs: tuple[CandidatePair, ...]
    report_path: str
