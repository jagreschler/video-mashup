from pathlib import Path

import numpy as np

from refine_videos import split_frame
from refine_videos import write_switch_video
from video_builders import patterned_frame
from video_mashup.queries.find_embedding_cuts import FindEmbeddingCuts
from video_mashup.queries.refine_shot_sequence import RefineShotSequence
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.refined_cut import RefinedCut
from video_mashup.value_objects.shot_transition import ShotTransition


def _cut(*, path_a: str, path_b: str, coarse_out: float, coarse_in: float, refined_out: float, refined_in: float, similarity: float) -> RefinedCut:
    return RefinedCut(
        path_a=path_a, path_b=path_b, coarse_out=coarse_out, coarse_in=coarse_in,
        refined_out=refined_out, refined_in=refined_in, similarity=similarity,
    )


def test_refined_cut_cache_saves_finds_and_loads_with_rounded_keys(tmp_path: Path) -> None:
    cache = RefinedCutCache(path=str(tmp_path / "fingerprints.sqlite3"))
    saved = _cut(
        path_a="/videos/beach.mp4", path_b="/videos/sunset.mp4", coarse_out=2.0004, coarse_in=2.0004,
        refined_out=2.25, refined_in=2.3, similarity=0.91,
    )
    cache.save(cut=saved)
    cache.save(cut=saved)
    found = cache.find(path_a="/videos/beach.mp4", path_b="/videos/sunset.mp4", coarse_out=2.0, coarse_in=2.0)
    assert found is not None
    assert found.refined_out == 2.25
    assert found.refined_in == 2.3
    assert found.similarity == 0.91
    loaded = cache.load_all()
    assert len(loaded) == 1
    key = ("/videos/beach.mp4", "/videos/sunset.mp4", 2.0, 2.0)
    assert key in loaded
    assert cache.find(path_a="/videos/beach.mp4", path_b="/videos/hike.mp4", coarse_out=2.0, coarse_in=2.0) is None


def _switch_pair(tmp_path: Path) -> tuple[CachedVideo, CachedVideo]:
    videos = tmp_path / "videos"
    videos.mkdir()
    before_a = split_frame(left=(0, 0, 255), right=(0, 0, 0))
    before_b = split_frame(left=(255, 0, 0), right=(0, 0, 0))
    after = patterned_frame(kind="checker")
    beach_path = videos / "beach.mp4"
    sunset_path = videos / "sunset.mp4"
    write_switch_video(path=beach_path, before=before_a, after=after, switch_at=2.25, fps=20.0, frame_count=100)
    write_switch_video(path=sunset_path, before=before_b, after=after, switch_at=2.25, fps=20.0, frame_count=100)
    beach = CachedVideo(id=1, path=str(beach_path), file_size=10, mtime_ns=1, fps=20.0, duration=5.0, sample_fps=2.0)
    sunset = CachedVideo(id=2, path=str(sunset_path), file_size=10, mtime_ns=2, fps=20.0, duration=5.0, sample_fps=2.0)
    return beach, sunset


def _sequence(*, beach: CachedVideo, sunset: CachedVideo) -> tuple[MashupShot, ...]:
    transition = ShotTransition(type="match", distance=0, from_seconds=2.0, to_seconds=2.0)
    first = MashupShot(index=1, video_path=beach.path, in_seconds=1.0, out_seconds=2.0, duration_seconds=1.0, transition_out=transition)
    second = MashupShot(index=2, video_path=sunset.path, in_seconds=2.0, out_seconds=5.0, duration_seconds=3.0, transition_out=None)
    return (first, second)


def test_refine_shot_sequence_reuses_cached_cut_after_videos_are_removed(tmp_path: Path) -> None:
    beach, sunset = _switch_pair(tmp_path)
    cache = RefinedCutCache(path=str(tmp_path / "fingerprints.sqlite3"))
    refiner = RefineShotSequence()
    shots = _sequence(beach=beach, sunset=sunset)
    first = refiner.call(shots=shots, videos=(beach, sunset), min_shot=1.0, max_shot=3.0, target_length=6.0, cache=cache)
    cut = first[0].transition_out
    assert cut is not None
    assert cut.from_seconds + 0.000001 >= 2.25
    cached = cache.find(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=2.0)
    assert cached is not None
    Path(beach.path).unlink()
    Path(sunset.path).unlink()
    second = refiner.call(shots=shots, videos=(beach, sunset), min_shot=1.0, max_shot=3.0, target_length=6.0, cache=cache)
    again = second[0].transition_out
    assert again is not None
    assert again.from_seconds == cut.from_seconds
    assert again.to_seconds == cut.to_seconds


def test_cache_find_hits_refined_timestamps_without_a_duplicate_row(tmp_path: Path) -> None:
    beach, sunset = _switch_pair(tmp_path)
    cache = RefinedCutCache(path=str(tmp_path / "fingerprints.sqlite3"))
    refiner = RefineShotSequence()
    first = refiner.call(shots=_sequence(beach=beach, sunset=sunset), videos=(beach, sunset), min_shot=1.0, max_shot=3.0, target_length=6.0, cache=cache)
    cut = first[0].transition_out
    assert cut is not None
    found = cache.find(path_a=beach.path, path_b=sunset.path, coarse_out=cut.from_seconds, coarse_in=cut.to_seconds)
    assert found is not None and found.refined_out == cut.from_seconds and found.refined_in == cut.to_seconds
    substituted = (
        MashupShot(index=1, video_path=beach.path, in_seconds=1.0, out_seconds=cut.from_seconds, duration_seconds=round(cut.from_seconds - 1.0, 3), transition_out=cut),
        MashupShot(index=2, video_path=sunset.path, in_seconds=cut.to_seconds, out_seconds=5.0, duration_seconds=round(5.0 - cut.to_seconds, 3), transition_out=None),
    )
    Path(beach.path).unlink()
    Path(sunset.path).unlink()
    second = refiner.call(shots=substituted, videos=(beach, sunset), min_shot=1.0, max_shot=3.0, target_length=6.0, cache=cache)
    again = second[0].transition_out
    assert again is not None and again.from_seconds == cut.from_seconds and again.to_seconds == cut.to_seconds
    assert len(cache.load_all()) == 1


def _blob(values: list[float]) -> bytes:
    return np.array(values, dtype=np.float16).tobytes()


def test_embedding_cuts_apply_cached_timestamps_and_blended_scores() -> None:
    beach = CachedVideo(id=1, path="/videos/beach.mp4", file_size=10, mtime_ns=1, fps=10.0, duration=8.0, sample_fps=2.0)
    sunset = CachedVideo(id=2, path="/videos/sunset.mp4", file_size=10, mtime_ns=2, fps=10.0, duration=8.0, sample_fps=2.0)
    early = _blob([1.0, 0.0, 0.0, 0.0])
    late = _blob([0.0, 1.0, 0.0, 0.0])
    embeddings = {1: ((0.0, early), (2.5, late)), 2: ((0.0, early), (2.5, late))}
    refined = {
        ("/videos/sunset.mp4", "/videos/beach.mp4", 0.0, 0.0): _cut(
            path_a="/videos/sunset.mp4", path_b="/videos/beach.mp4", coarse_out=0.0, coarse_in=0.0,
            refined_out=0.2, refined_in=0.1, similarity=0.1,
        ),
        ("/videos/beach.mp4", "/videos/sunset.mp4", 2.5, 2.5): _cut(
            path_a="/videos/beach.mp4", path_b="/videos/sunset.mp4", coarse_out=2.5, coarse_in=2.5,
            refined_out=2.7, refined_in=2.8, similarity=0.95,
        ),
    }
    finder = FindEmbeddingCuts()
    pairs = finder.call(videos=(beach, sunset), embeddings=embeddings, min_similarity=0.65, refined_cuts=refined)
    assert len(pairs) == 1
    cuts = pairs[0].cuts
    assert len(cuts) == 2
    assert cuts[0].time_a == 2.7
    assert cuts[0].time_b == 2.8
    assert cuts[0].similarity is not None and cuts[1].similarity is not None
    assert cuts[0].similarity > cuts[1].similarity
    assert cuts[1].time_a == 0.1
    assert cuts[1].time_b == 0.2
    assert abs(cuts[0].similarity - (0.5 * 1.0 + 0.5 * 0.95)) < 0.001
    assert abs(cuts[1].similarity - (0.5 * 1.0 + 0.5 * 0.1)) < 0.001
