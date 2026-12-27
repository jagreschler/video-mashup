from pathlib import Path

from video_mashup.commands.refine_match_cut import RefineMatchCut
from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.queries.evaluate_seam_cut import EvaluateSeamCut
from video_mashup.queries.find_embedding_openings import FindEmbeddingOpenings
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.planned_cut import PlannedCut


def test_find_embedding_openings_caps_at_twenty_five() -> None:
    videos, pairs, by_path = _many_openings()
    opener = FindEmbeddingOpenings()
    starts = opener.call(videos=videos, pairs=pairs, min_shot=1.0, by_path=by_path, used_count=100)
    assert len(starts) == 25


def test_build_embedding_shots_stops_after_high_seamless_full_plan() -> None:
    videos, pairs = _high_then_low_pairs()
    seen = []

    def on_progress(index: int, total: int, label: str) -> None:
        seen.append((index, total, label))

    builder = BuildEmbeddingShots()
    shots = builder.call(
        videos=videos, embeddings={}, target_length=6.0, min_shot=2.0, max_shot=5.0,
        min_similarity=0.65, refine=False, pairs=pairs, on_progress=on_progress,
    )
    assert len(shots) > 0
    assert len(seen) > 0
    total = seen[0][1]
    assert total > 1
    assert len(seen) < total


def test_evaluate_seam_cut_stops_after_high_visual_score(tmp_path: Path, monkeypatch) -> None:
    current, first, second = _seam_videos(tmp_path=tmp_path)
    calls = []

    def fake_refine(self, **kwargs):
        calls.append(kwargs["path_b"])
        return (2.5, 2.5, 0.90)

    monkeypatch.setattr(RefineMatchCut, "call", fake_refine)
    first_cut = PlannedCut(video_b=first, from_seconds=2.5, to_seconds=2.5, distance=0, type="match")
    second_cut = PlannedCut(video_b=second, from_seconds=2.5, to_seconds=2.5, distance=0, type="match")
    candidates = ((0.99, first_cut), (0.80, second_cut))
    evaluator = EvaluateSeamCut()
    chosen = evaluator.call(
        candidates=candidates, current=current, current_in=0.0, min_shot=2.0, max_shot=5.0,
        remaining=6.0, refine=True, cache=None, min_visual_score=0.55, min_in_by_path={}, last_used={},
    )
    assert chosen is not None
    assert chosen[0].video_b.path == first.path
    assert calls == [first.path]


def _video(*, video_id: int, path: str) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=path, file_size=10, mtime_ns=video_id, fps=10.0, duration=8.0, sample_fps=2.0,
    )


def _many_openings():
    videos = []
    pairs = []
    by_path = {}
    for index in range(21):
        path = f"/videos/clip_{index}.mp4"
        item = _video(video_id=index + 1, path=path)
        videos.append(item)
        by_path[path] = item
    hub = videos[0]
    for index in range(1, 21):
        other = videos[index]
        cut = MatchCut(
            path_a=hub.path, path_b=other.path, time_a=1.0 + index * 0.1, time_b=2.0 + index * 0.1,
            distance=0, similarity=0.90,
        )
        pair = CandidatePair(
            path_a=hub.path, path_b=other.path, cuts=(cut,), best_distance=0, average_distance=0.0,
        )
        pairs.append(pair)
    return tuple(videos), tuple(pairs), by_path


def _high_then_low_pairs():
    beach = _video(video_id=1, path="/videos/beach.mp4")
    sunset = _video(video_id=2, path="/videos/sunset.mp4")
    hike = _video(video_id=3, path="/videos/hike.mp4")
    high = MatchCut(path_a=beach.path, path_b=sunset.path, time_a=2.5, time_b=0.0, distance=0, similarity=0.95)
    low = MatchCut(path_a=beach.path, path_b=hike.path, time_a=3.0, time_b=0.0, distance=0, similarity=0.70)
    pairs = (
        CandidatePair(path_a=beach.path, path_b=sunset.path, cuts=(high,), best_distance=0, average_distance=0.0),
        CandidatePair(path_a=beach.path, path_b=hike.path, cuts=(low,), best_distance=0, average_distance=0.0),
    )
    return (beach, sunset, hike), pairs


def _seam_videos(*, tmp_path: Path):
    beach = tmp_path / "beach.mp4"
    sunset = tmp_path / "sunset.mp4"
    hike = tmp_path / "hike.mp4"
    beach.write_bytes(b"clip")
    sunset.write_bytes(b"clip")
    hike.write_bytes(b"clip")
    current = _video(video_id=1, path=str(beach))
    first = _video(video_id=2, path=str(sunset))
    second = _video(video_id=3, path=str(hike))
    return current, first, second
