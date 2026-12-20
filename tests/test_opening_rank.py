from matching_library import video
from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.find_embedding_openings import FindEmbeddingOpenings
from video_mashup.queries.find_opening_shot import FindOpeningShot
from video_mashup.queries.walk_embedding_shots import WalkEmbeddingShots
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut


def _twin(video_id: int) -> CachedVideo:
    return CachedVideo(
        id=video_id, path="/v/same.mp4", file_size=10 + video_id, mtime_ns=video_id,
        fps=10.0, duration=8.0, sample_fps=2.0)


def test_opening_sort_ignores_cached_video_ties() -> None:
    left = _twin(1)
    right = _twin(2)
    embedding_ranked = [(-0.9, -6.0, left.path, 1.0, left), (-0.9, -6.0, right.path, 1.0, right)]
    hash_ranked = [(2, -6.0, left.path, 1.0, left, 3.0), (2, -6.0, right.path, 1.0, right, 3.5)]
    raised = False
    try:
        list(embedding_ranked).sort()
    except TypeError:
        raised = True
    assert raised is True
    embedding_ranked.sort(key=FindEmbeddingOpenings()._opening_key)
    hash_ranked.sort(key=FindOpeningShot()._opening_key)
    assert embedding_ranked[0][4].path == "/v/same.mp4"
    assert hash_ranked[0][5] == 3.0


def test_embedding_plan_prefers_higher_average_similarity(monkeypatch) -> None:
    videos = (video(1, "/v/low.mp4"), video(2, "/v/high.mp4"), video(3, "/v/end.mp4"))
    low = MatchCut(path_a="/v/low.mp4", path_b="/v/end.mp4", time_a=2.0, time_b=0.0, distance=0, similarity=0.70)
    high = MatchCut(path_a="/v/high.mp4", path_b="/v/end.mp4", time_a=2.0, time_b=0.0, distance=0, similarity=0.95)
    pairs = (
        CandidatePair(path_a="/v/low.mp4", path_b="/v/end.mp4", cuts=(low,), best_distance=0, average_distance=0.0),
        CandidatePair(path_a="/v/high.mp4", path_b="/v/end.mp4", cuts=(high,), best_distance=0, average_distance=0.0),
    )

    def fake_call(self, **kwargs):
        return pairs

    monkeypatch.setattr(FindEmbeddingCuts, "call", fake_call)
    shots = BuildEmbeddingShots().call(
        videos=videos, embeddings={}, target_length=6.0, min_shot=2.0, max_shot=5.0, min_similarity=0.65)
    assert shots[0].video_path == "/v/high.mp4"
    assert shots[0].transition_out is not None
    builder = BuildEmbeddingShots()
    walker = WalkEmbeddingShots()
    by_path = {item.path: item for item in videos}
    low_shots, low_min, low_avg = walker.call(
        current=videos[0], current_in=0.0, pairs=pairs, by_path=by_path, target_length=6.0,
        min_shot=2.0, max_shot=5.0, max_videos=8, refine=False, cache=None, min_visual_score=0.55)
    high_shots, high_min, high_avg = walker.call(
        current=videos[1], current_in=0.0, pairs=pairs, by_path=by_path, target_length=6.0,
        min_shot=2.0, max_shot=5.0, max_videos=8, refine=False, cache=None, min_visual_score=0.55)
    assert low_avg == 0.70
    assert high_avg == 0.95
    low_key = builder._key(shots=low_shots, target_length=6.0, min_similarity=low_min, avg_similarity=low_avg)
    high_key = builder._key(shots=high_shots, target_length=6.0, min_similarity=high_min, avg_similarity=high_avg)
    assert high_key > low_key
