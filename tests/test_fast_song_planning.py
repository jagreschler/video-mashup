import time

import numpy as np

from video_mashup.queries.build_embedding_index import BuildEmbeddingIndex
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.cosine_matrix import CosineMatrix
from video_mashup.queries.find_song_live_choices import FindSongLiveChoices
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
    grouped = GroupStoredFrames().call(frames=frames)
    index = BuildEmbeddingIndex().call(embeddings=embeddings)
    return SongSearchSettings(
        videos=videos, grouped=grouped, durations=(2.0, 2.0), max_distance=max_distance, max_videos=8,
        embeddings=embeddings, embedding_index=index, different_dates=False, same_name=False,
        min_similarity=min_similarity, pairs=None, refined_cuts=None, pair_counts={},
    )


def test_near_cursor_match_beats_a_later_higher_score() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=10.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=90.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    near = _blob([0.8, 0.6, 0.0, 0.0])
    embeddings = {1: ((2.0, source),), 2: ((4.0, near), (82.0, source))}
    frames = (
        _frame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=4.0, fingerprint="0000000000000001"),
        _frame(video_id=2, time=82.0, fingerprint="0000000000000000"),
    )
    settings = _settings(videos=(beach, sunset), frames=frames, embeddings=embeddings, max_distance=10, min_similarity=0.65)
    finder = FindSongLiveChoices()
    found = finder.call(
        current=beach, out_time=2.0, settings=settings, used={beach.path}, cursors={sunset.path: 0.0},
        needed=2.0, pair_counts={},
    )
    assert len(found) == 1
    assert found[0].video.path == sunset.path
    assert found[0].to_seconds == 4.0
    hash_settings = _settings(videos=(beach, sunset), frames=frames, embeddings={}, max_distance=10, min_similarity=0.65)
    hash_found = finder.call(
        current=beach, out_time=2.0, settings=hash_settings, used={beach.path}, cursors={sunset.path: 0.0},
        needed=2.0, pair_counts={},
    )
    assert len(hash_found) == 1
    assert hash_found[0].to_seconds == 4.0


def test_later_forward_match_is_used_when_the_near_window_is_empty() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=10.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=90.0)
    source = _blob([1.0, 0.0, 0.0, 0.0])
    miss = _blob([0.0, 1.0, 0.0, 0.0])
    embeddings = {1: ((2.0, source),), 2: ((4.0, miss), (40.0, source))}
    frames = (
        _frame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=4.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=2, time=40.0, fingerprint="0000000000000000"),
    )
    settings = _settings(videos=(beach, sunset), frames=frames, embeddings=embeddings, max_distance=4, min_similarity=0.65)
    finder = FindSongLiveChoices()
    found = finder.call(
        current=beach, out_time=2.0, settings=settings, used={beach.path}, cursors={sunset.path: 0.0},
        needed=2.0, pair_counts={},
    )
    assert len(found) == 1
    assert found[0].to_seconds == 40.0
    hash_settings = _settings(videos=(beach, sunset), frames=frames, embeddings={}, max_distance=4, min_similarity=0.65)
    hash_found = finder.call(
        current=beach, out_time=2.0, settings=hash_settings, used={beach.path}, cursors={sunset.path: 0.0},
        needed=2.0, pair_counts={},
    )
    assert len(hash_found) == 1
    assert hash_found[0].to_seconds == 40.0


def test_song_plan_pulls_in_a_fresh_video_when_the_set_runs_dry() -> None:
    videos = (
        _video(video_id=1, name="beach.mp4", duration=6.0),
        _video(video_id=2, name="sunset.mp4", duration=6.0),
        _video(video_id=3, name="hike.mp4", duration=6.0),
    )
    blob = _blob([1.0, 0.0, 0.0, 0.0])
    embeddings = {}
    frames = []
    for video in videos:
        embeddings[video.id] = ((0.0, blob), (2.0, blob), (4.0, blob))
        for stamp in (0.0, 2.0, 4.0):
            frames.append(_frame(video_id=video.id, time=stamp, fingerprint="0000000000000000"))
    builder = BuildSongShots()
    shots = builder.call(
        videos=videos, frames=tuple(frames), durations=(2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0),
        max_distance=10, max_videos=2, refine=False, embeddings=embeddings,
    )
    used = set()
    for shot in shots:
        used.add(shot.video_path)
    assert len(shots) == 7
    assert len(used) == 3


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
    finder = FindSongLiveChoices()
    started = time.perf_counter()
    found = ()
    for _step in range(40):
        found = finder.call(
            current=beach, out_time=0.0, settings=settings, used={beach.path}, cursors={sunset.path: 0.0},
            needed=2.0, pair_counts={},
        )
    elapsed = time.perf_counter() - started
    assert len(found) == 1
    assert found[0].video.path == sunset.path
    assert elapsed < 1.0
