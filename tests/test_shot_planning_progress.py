import numpy as np

from video_mashup.queries.build_embedding_shots import BuildEmbeddingShots
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition


def test_build_embedding_shots_reports_planning_progress() -> None:
    videos, embeddings = _library()
    seen = []

    def on_progress(index: int, total: int, label: str) -> None:
        seen.append((index, total, label))

    builder = BuildEmbeddingShots()
    shots = builder.call(
        videos=videos, embeddings=embeddings, target_length=6.0, min_shot=2.0, max_shot=5.0,
        min_similarity=0.65, refine=False, on_progress=on_progress,
    )
    assert len(shots) > 0
    assert len(seen) > 0
    first = seen[0]
    total = first[1]
    assert first == (1, total, f"Planning shots (1/{total})...")
    last = seen[-1]
    assert last[0] <= total
    assert last[2] == f"Planning shots ({last[0]}/{total})..."


def test_build_embedding_shots_works_without_progress() -> None:
    videos, embeddings = _library()
    builder = BuildEmbeddingShots()
    shots = builder.call(
        videos=videos, embeddings=embeddings, target_length=6.0, min_shot=2.0, max_shot=5.0,
        min_similarity=0.65, refine=False, on_progress=None,
    )
    assert len(shots) > 0


def test_refine_shot_sequence_reports_cut_progress() -> None:
    videos, shots = _sequence()
    seen = []

    def on_progress(index: int, total: int, label: str) -> None:
        seen.append((index, total, label))

    refiner = RefineShotSequence()
    updated = refiner.call(
        shots=shots, videos=videos, min_shot=1.0, max_shot=3.0, target_length=6.0, on_progress=on_progress,
    )
    assert len(updated) == 2
    assert seen == [(1, 1, "Refining cuts (1/1)...")]


def test_refine_shot_sequence_works_without_progress() -> None:
    videos, shots = _sequence()
    refiner = RefineShotSequence()
    updated = refiner.call(
        shots=shots, videos=videos, min_shot=1.0, max_shot=3.0, target_length=6.0, on_progress=None,
    )
    assert len(updated) == 2


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _library() -> tuple[tuple[CachedVideo, ...], dict]:
    beach = CachedVideo(id=1, path="/videos/beach.mp4", file_size=10, mtime_ns=1, fps=10.0, duration=8.0, sample_fps=2.0)
    sunset = CachedVideo(id=2, path="/videos/sunset.mp4", file_size=10, mtime_ns=2, fps=10.0, duration=8.0, sample_fps=2.0)
    frames = ((0.0, _blob([1.0, 0.0, 0.0, 0.0])), (2.5, _blob([1.0, 0.0, 0.0, 0.0])), (5.0, _blob([1.0, 0.0, 0.0, 0.0])))
    return (beach, sunset), {1: frames, 2: frames}


def _sequence() -> tuple[tuple[CachedVideo, ...], tuple[MashupShot, ...]]:
    beach = CachedVideo(id=1, path="/videos/beach.mp4", file_size=10, mtime_ns=1, fps=10.0, duration=8.0, sample_fps=2.0)
    sunset = CachedVideo(id=2, path="/videos/sunset.mp4", file_size=10, mtime_ns=2, fps=10.0, duration=8.0, sample_fps=2.0)
    transition = ShotTransition(type="match", distance=0, from_seconds=2.0, to_seconds=2.0)
    first = MashupShot(
        index=1, video_path=beach.path, in_seconds=1.0, out_seconds=2.0, duration_seconds=1.0, transition_out=transition,
    )
    second = MashupShot(
        index=2, video_path=sunset.path, in_seconds=2.0, out_seconds=5.0, duration_seconds=3.0, transition_out=None,
    )
    return (beach, sunset), (first, second)
