import time

import numpy as np

from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.cosine_matrix import CosineMatrix
from video_mashup.queries.find_song_live_choice import FindSongLiveChoice
from video_mashup.queries.group_stored_frames import GroupStoredFrames
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.song_search_settings import SongSearchSettings
from video_mashup.value_objects.stored_frame import StoredFrame


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _video(*, video_id: int, name: str, duration: float) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=1, fps=10.0,
        duration=duration, sample_fps=2.0,
    )


def _frame(*, video_id: int, time: float, fingerprint: str) -> StoredFrame:
    return StoredFrame(video_id=video_id, time=time, fingerprint=fingerprint)


def _settings(*, videos, frames, embeddings, max_distance: int, min_similarity: float) -> SongSearchSettings:
    grouper = GroupStoredFrames()
    grouped = grouper.call(frames=frames)
    indexer = BuildEmbeddingIndex()
    index = indexer.call(embeddings=embeddings)
    return SongSearchSettings(
        videos=videos, grouped=grouped, durations=(2.0, 2.0), max_distance=max_distance, max_videos=8,
        embedding_index=index, different_dates=False, same_name=False,
        min_similarity=min_similarity, refined_cuts=None,
    )


def test_song_cut_uses_a_better_match_after_20_seconds() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=10.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=90.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    near = _blob([0.8, 0.6, 0.0, 0.0])
    embeddings = {1: ((0.0, source), (2.0, source)), 2: ((4.0, near), (40.0, source))}
    frames = (
        _frame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=4.0, fingerprint="0000000000000001"),
        _frame(video_id=2, time=40.0, fingerprint="0000000000000000"),
    )
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset), frames=frames, durations=(2.0, 2.0, 2.0),
        max_distance=10, max_videos=2, refine=False, embeddings=embeddings, pairs=(),
    )
    assert shots[1].video_path == sunset.path
    assert shots[1].in_seconds == 40.0
    hash_shots = builder.call(
        videos=(beach, sunset), frames=frames, durations=(2.0, 2.0, 2.0),
        max_distance=10, max_videos=2, refine=False, embeddings={}, pairs=(),
    )
    assert hash_shots[1].video_path == sunset.path
    assert hash_shots[1].in_seconds == 40.0


def test_song_uses_different_moments_before_showing_one_again() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=20.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=40.0)
    blob = _blob([1.0, 0.0, 0.0, 0.0])
    embeddings = {
        1: ((0.0, blob), (2.0, blob), (4.0, blob)),
        2: ((0.0, blob), (8.0, blob), (16.0, blob), (24.0, blob)),
    }
    frames = (
        _frame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=8.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=16.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=24.0, fingerprint="0000000000000000"),
    )
    builder = BuildSongShots()
    durations = (2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0)
    shots = builder.call(
        videos=(beach, sunset), frames=frames, durations=durations,
        max_distance=0, max_videos=2, refine=False, embeddings=embeddings, pairs=(),
    )
    moments = []
    for shot in shots:
        if shot.video_path == sunset.path:
            moments.append(shot.in_seconds)
    assert len(shots) == 8
    assert moments[:4] == [0.0, 8.0, 16.0, 24.0]
    hash_shots = builder.call(
        videos=(beach, sunset), frames=frames, durations=durations,
        max_distance=0, max_videos=2, refine=False, embeddings={}, pairs=(),
    )
    hash_moments = []
    for shot in hash_shots:
        if shot.video_path == sunset.path:
            hash_moments.append(shot.in_seconds)
    assert hash_moments[:4] == [0.0, 8.0, 16.0, 24.0]
    only = {1: ((0.0, blob), (2.0, blob)), 2: ((0.0, blob),)}
    only_frames = (
        _frame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=0.0, fingerprint="0000000000000000"),
    )
    finished = builder.call(
        videos=(beach, sunset), frames=only_frames, durations=durations,
        max_distance=0, max_videos=2, refine=False, embeddings=only, pairs=(),
    )
    assert len(finished) == 8


def test_embedding_index_matches_cosine_and_stays_fast() -> None:
    source = _blob([1.0, 0.0, 0.0, 0.0])
    near = _blob([0.8, 0.6, 0.0, 0.0])
    embeddings = {1: ((0.0, source), (2.0, near)), 2: ((0.0, near), (2.0, source))}
    builder = BuildEmbeddingIndex()
    index = builder.call(embeddings=embeddings)
    times, matrix = index[1]
    decoder = CosineMatrix()
    decoded = decoder.decode(blobs=(source, near))
    assert list(times) == [0.0, 2.0]
    assert matrix.dtype == np.float32
    assert np.allclose(matrix, decoded)
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    frames = (_frame(video_id=1, time=0.0, fingerprint="0000000000000000"), _frame(video_id=2, time=2.0, fingerprint="0000000000000000"))
    settings = _settings(videos=(beach, sunset), frames=frames, embeddings=embeddings, max_distance=10, min_similarity=0.65)
    finder = FindSongLiveChoice()
    started = time.perf_counter()
    found = None
    for _step in range(40):
        found = finder.call(
            current=beach, out_time=0.0, settings=settings, used={beach.path}, needed=2.0, shots=(),
        )
    elapsed = time.perf_counter() - started
    assert found is not None
    assert found.video.path == sunset.path
    assert elapsed < 1.0
