import numpy as np

from video_mashup.factories.shot_strategy_factory import ShotStrategyFactory
from video_mashup.strategies.embedding_match_strategy import EmbeddingMatchStrategy
from video_mashup.strategies.hash_match_strategy import HashMatchStrategy
from video_mashup.strategies.song_match_strategy import SongMatchStrategy
from video_mashup.value_objects.cached_video import CachedVideo
from video_mashup.value_objects.stored_frame import StoredFrame


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _video(*, video_id: int, name: str) -> CachedVideo:
    return CachedVideo(
        id=video_id, path=f"/videos/{name}", file_size=10, mtime_ns=1, fps=10.0,
        duration=8.0, sample_fps=2.0,
    )


def _frames(*, videos: tuple[CachedVideo, ...]) -> tuple[StoredFrame, ...]:
    frames = []
    for video in videos:
        for time in (0.0, 2.0, 4.0, 6.0):
            frames.append(StoredFrame(video_id=video.id, time=time, fingerprint="0000000000000000"))
    return tuple(frames)


def _embeddings(*, videos: tuple[CachedVideo, ...]) -> dict:
    blob = _blob([1.0, 0.0, 0.0, 0.0])
    embeddings = {}
    for video in videos:
        embeddings[video.id] = ((0.0, blob), (2.0, blob), (4.0, blob), (6.0, blob))
    return embeddings


def _choose(**overrides):
    beach = _video(video_id=1, name="beach.mp4")
    sunset = _video(video_id=2, name="sunset.mp4")
    hike = _video(video_id=3, name="hike.mp4")
    videos = (beach, sunset, hike)
    arguments = {
        "videos": videos,
        "frames": _frames(videos=videos),
        "embeddings": {},
        "shot_durations": None,
        "target_length": 6.0,
        "min_shot": 2.0,
        "max_shot": 4.0,
        "max_distance": 10,
        "different_dates": False,
        "refine": False,
        "min_similarity": 0.65,
        "same_name": False,
        "max_videos": 8,
        "used_combos": (),
        "cache": None,
        "refined_cuts": None,
        "pairs": None,
    }
    arguments.update(overrides)
    factory = ShotStrategyFactory()
    return factory.call(**arguments)


def test_song_strategy_builds_shots_from_song_durations() -> None:
    strategy = _choose(shot_durations=(2.0, 2.0, 2.0))
    assert isinstance(strategy, SongMatchStrategy)
    shots = strategy.call()
    assert len(shots) == 3
    for shot in shots:
        assert shot.duration_seconds == 2.0


def test_embedding_strategy_plans_when_two_videos_have_embeddings() -> None:
    beach = _video(video_id=1, name="beach.mp4")
    sunset = _video(video_id=2, name="sunset.mp4")
    hike = _video(video_id=3, name="hike.mp4")
    embedded = (beach, sunset)
    strategy = _choose(
        videos=(beach, sunset, hike),
        frames=_frames(videos=(beach, sunset, hike)),
        embeddings=_embeddings(videos=embedded),
    )
    assert isinstance(strategy, EmbeddingMatchStrategy)
    shots = strategy.call()
    assert len(shots) >= 2
    used = set()
    for shot in shots:
        used.add(shot.video_path)
        assert shot.video_path != hike.path
    assert beach.path in used
    assert sunset.path in used


def test_hash_strategy_plans_when_embeddings_are_missing() -> None:
    strategy = _choose(embeddings={})
    assert isinstance(strategy, HashMatchStrategy)
    shots = strategy.call()
    assert len(shots) >= 2
    total = 0.0
    for shot in shots:
        total = total + shot.duration_seconds
    assert total + 0.0005 >= 6.0
