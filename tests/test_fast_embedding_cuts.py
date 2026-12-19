import math

import numpy as np

from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.value_objects.cached_video import CachedVideo


def _blob(angle: float) -> bytes:
    vector = np.array([math.cos(angle), math.sin(angle)], dtype=np.float16)
    return vector.tobytes()


def _video(*, video_id: int, name: str) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=video_id,
        fps=10.0, duration=30.0, sample_fps=2.0,
    )


def _frames(angles: tuple[float, ...], times: tuple[float, ...]) -> tuple[tuple[float, bytes], ...]:
    frames = []
    for time, angle in zip(times, angles):
        frames.append((time, _blob(angle)))
    return tuple(frames)


def test_embedding_cuts_skip_pairs_below_min_similarity() -> None:
    videos = (_video(video_id=1, name="beach.mp4"), _video(video_id=2, name="sunset.mp4"))
    embeddings = {
        1: _frames((0.0, 0.0), (0.0, 2.5)),
        2: _frames((math.pi / 2, math.pi / 2), (0.0, 2.5)),
    }
    finder = FindEmbeddingCuts()
    pairs = finder.call(videos=videos, embeddings=embeddings, min_similarity=0.65)
    assert pairs == ()


def test_embedding_cuts_keep_strongest_distinct_cuts_and_cap_max_cuts() -> None:
    times = (0.0, 0.5, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0)
    angles_a = (0.0, 0.01, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55)
    angles_b = (0.02, 0.03, 0.12, 0.17, 0.22, 0.27, 0.32, 0.37, 0.42, 0.47, 0.52, 0.90)
    videos = (_video(video_id=1, name="hike.mp4"), _video(video_id=2, name="city.mp4"))
    embeddings = {1: _frames(angles_a, times), 2: _frames(angles_b, times)}
    finder = FindEmbeddingCuts()
    pairs = finder.call(videos=videos, embeddings=embeddings, min_similarity=0.65, max_cuts=4)
    assert len(pairs) == 1
    cuts = pairs[0].cuts
    assert len(cuts) == 4
    scores = [cut.similarity for cut in cuts]
    assert scores == sorted(scores, reverse=True)
    assert scores[0] is not None and scores[0] > scores[-1]
    for index, cut in enumerate(cuts):
        for other in cuts[index + 1 :]:
            close_a = abs(cut.time_a - other.time_a) < 2.0
            close_b = abs(cut.time_b - other.time_b) < 2.0
            assert close_a is False or close_b is False
    rows = [cut.time_a for cut in cuts]
    assert len(rows) == len(set(rows))
    uncapped = finder.call(videos=videos, embeddings=embeddings, min_similarity=0.65, max_cuts=20)
    assert len(uncapped[0].cuts) > 4
    assert cuts[0].similarity == uncapped[0].cuts[0].similarity
    assert cuts[0].time_a == uncapped[0].cuts[0].time_a
    assert cuts[0].time_b == uncapped[0].cuts[0].time_b
    kept_times = {(cut.time_a, cut.time_b) for cut in uncapped[0].cuts}
    near_pair = (0.0, 0.0) in kept_times and (0.5, 0.5) in kept_times
    assert near_pair is False
