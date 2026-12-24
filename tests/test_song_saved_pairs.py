import numpy as np

from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.candidate_pair import CandidatePair
from video_mashup.value_objects.match_cut import MatchCut
from video_mashup.value_objects.stored_frame import StoredFrame


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()

def _video(*, video_id: int, name: str, duration: float) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=1, fps=10.0,
        duration=duration, sample_fps=2.0,
    )

def _frame(*, video_id: int, time: float, fingerprint: str = "0000000000000000") -> StoredFrame:
    return StoredFrame(video_id=video_id, time=time, fingerprint=fingerprint)

def _pair(*, path_a: str, path_b: str, similarity: float | None, distance: int) -> CandidatePair:
    cut = MatchCut(
        path_a=path_a, path_b=path_b, time_a=1.0, time_b=3.0, distance=distance, similarity=similarity,
    )
    return CandidatePair(path_a=path_a, path_b=path_b, cuts=(cut,), best_distance=distance, average_distance=float(distance))

def test_saved_pair_is_chosen_over_a_better_live_match() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = _video(video_id=3, name="hike.mp4", duration=8.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    saved = _blob([0.8, 0.6, 0.0, 0.0])
    embeddings = {
        1: ((0.0, source), (2.0, source)),
        2: ((0.0, saved), (2.0, saved)),
        3: ((0.0, source), (2.0, source)),
    }
    frames = (
        _frame(video_id=1, time=0.0), _frame(video_id=1, time=2.0),
        _frame(video_id=2, time=0.0), _frame(video_id=2, time=2.0),
        _frame(video_id=3, time=0.0), _frame(video_id=3, time=2.0),
    )
    pairs = (_pair(path_a=beach.path, path_b=sunset.path, similarity=0.8, distance=0),)
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=frames, durations=(2.0, 2.0, 2.0),
        max_distance=10, max_videos=3, refine=False, embeddings=embeddings, pairs=pairs,
    )
    assert shots[1].video_path == sunset.path


def test_saved_pair_works_when_the_current_video_is_stored_second() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = _video(video_id=3, name="hike.mp4", duration=8.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    saved = _blob([0.8, 0.6, 0.0, 0.0])
    embeddings = {
        1: ((0.0, source), (2.0, source)),
        2: ((0.0, saved), (2.0, saved)),
        3: ((0.0, source), (2.0, source)),
    }
    frames = (
        _frame(video_id=1, time=0.0), _frame(video_id=2, time=0.0), _frame(video_id=3, time=0.0),
    )
    pairs = (_pair(path_a=sunset.path, path_b=beach.path, similarity=0.8, distance=0),)
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=frames, durations=(2.0, 2.0),
        max_distance=10, max_videos=3, refine=False, embeddings=embeddings, pairs=pairs,
    )
    assert shots[1].video_path == sunset.path


def test_saved_pair_with_the_lowest_count_wins() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = _video(video_id=3, name="hike.mp4", duration=8.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    weaker = _blob([0.8, 0.6, 0.0, 0.0])
    embeddings = {
        1: ((0.0, source), (2.0, source), (4.0, source)),
        2: ((0.0, weaker), (2.0, weaker), (4.0, weaker)),
        3: ((0.0, source), (2.0, source), (4.0, source)),
    }
    frames = (
        _frame(video_id=1, time=0.0), _frame(video_id=2, time=0.0), _frame(video_id=3, time=0.0),
    )
    pairs = (
        _pair(path_a=beach.path, path_b=sunset.path, similarity=0.8, distance=0),
        _pair(path_a=beach.path, path_b=hike.path, similarity=1.0, distance=0),
        _pair(path_a=sunset.path, path_b=hike.path, similarity=0.8, distance=0),
    )
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=frames, durations=(2.0, 2.0, 2.0, 2.0, 2.0),
        max_distance=10, max_videos=3, refine=False, embeddings=embeddings, pairs=pairs,
    )
    assert shots[1].video_path == hike.path
    assert shots[2].video_path == sunset.path


def test_live_search_fills_one_cut_and_the_next_cut_uses_saved_pairs() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = _video(video_id=3, name="hike.mp4", duration=8.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    other = _blob([0.0, 1.0, 0.0, 0.0])
    embeddings = {
        1: ((0.0, source), (2.0, source), (4.0, source)),
        2: ((0.0, source), (2.0, other), (4.0, other)),
        3: ((0.0, other), (2.0, other), (4.0, other)),
    }
    frames = (
        _frame(video_id=1, time=0.0), _frame(video_id=2, time=0.0), _frame(video_id=3, time=0.0),
    )
    pairs = (
        _pair(path_a=beach.path, path_b=sunset.path, similarity=1.0, distance=0),
        _pair(path_a=hike.path, path_b=sunset.path, similarity=1.0, distance=0),
    )
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=frames, durations=(2.0, 2.0, 2.0, 2.0),
        max_distance=10, max_videos=3, refine=False, embeddings=embeddings, pairs=pairs,
    )
    assert shots[1].video_path == sunset.path
    assert shots[2].video_path == hike.path
    assert shots[3].video_path == sunset.path


def test_hash_saved_pair_without_similarity_is_used() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = _video(video_id=3, name="hike.mp4", duration=8.0)
    frames = (
        _frame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=0.0, fingerprint="0000000000000001"),
        _frame(video_id=3, time=0.0, fingerprint="0000000000000000"),
    )
    pairs = (_pair(path_a=beach.path, path_b=sunset.path, similarity=None, distance=1),)
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=frames, durations=(2.0, 2.0),
        max_distance=10, max_videos=3, refine=False, embeddings={}, pairs=pairs,
    )
    assert shots[1].video_path == sunset.path

