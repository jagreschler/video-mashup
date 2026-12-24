import numpy as np

from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.value_objects.cached_video import CachedVideo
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


def test_song_plan_reuses_footage_after_forward_footage_runs_out() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=4.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=4.0)
    blob = _blob([1.0, 0.0, 0.0, 0.0])
    embeddings = {
        1: ((0.0, blob), (2.0, blob)),
        2: ((0.0, blob), (2.0, blob)),
    }
    frames = (
        _frame(video_id=1, time=0.0),
        _frame(video_id=1, time=2.0),
        _frame(video_id=2, time=0.0),
        _frame(video_id=2, time=2.0),
    )
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset), frames=frames, durations=(2.0, 2.0, 2.0, 2.0, 2.0, 2.0),
        max_distance=10, max_videos=2, refine=False, embeddings=embeddings,
    )
    assert len(shots) == 6
    reused = False
    seen = {}
    for shot in shots:
        previous = seen.get(shot.video_path)
        if previous is not None and shot.in_seconds + 0.0005 < previous:
            reused = True
        seen[shot.video_path] = shot.out_seconds
    assert reused is True
    index = 1
    while index < len(shots):
        assert shots[index].video_path != shots[index - 1].video_path
        index = index + 1


def test_song_plan_does_not_bounce_between_the_same_two_videos() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = _video(video_id=3, name="hike.mp4", duration=8.0)
    best = _blob([1.0, 0.0, 0.0, 0.0])
    good = _blob([0.9, 0.435889894, 0.0, 0.0])
    embeddings = {
        1: ((0.0, best), (2.0, best), (4.0, best), (6.0, best)),
        2: ((0.0, best), (2.0, best), (4.0, best), (6.0, best)),
        3: ((0.0, good), (2.0, good), (4.0, good), (6.0, good)),
    }
    frames = []
    for video in (beach, sunset, hike):
        for stamp in (0.0, 2.0, 4.0, 6.0):
            frames.append(_frame(video_id=video.id, time=stamp))
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=tuple(frames),
        durations=(2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0),
        max_distance=10, max_videos=3, refine=False, embeddings=embeddings,
    )
    used = set()
    for shot in shots:
        used.add(shot.video_path)
    assert len(shots) == 8
    assert hike.path in used


def test_song_plan_pulls_in_a_fresh_video_when_the_set_has_no_cut() -> None:
    beach = _video(video_id=1, name="beach.mp4", duration=12.0)
    sunset = _video(video_id=2, name="sunset.mp4", duration=12.0)
    hike = _video(video_id=3, name="hike.mp4", duration=12.0)
    same = _blob([1.0, 0.0, 0.0, 0.0])
    other = _blob([0.0, 1.0, 0.0, 0.0])
    embeddings = {
        1: ((0.0, same), (2.0, same), (4.0, same), (6.0, same), (8.0, same), (10.0, same)),
        2: ((0.0, same), (2.0, other), (4.0, other), (6.0, other), (8.0, other), (10.0, other)),
        3: ((0.0, other), (2.0, other), (4.0, other), (6.0, other), (8.0, other), (10.0, other)),
    }
    frames = (
        _frame(video_id=1, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=2.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=4.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=6.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=8.0, fingerprint="0000000000000000"),
        _frame(video_id=1, time=10.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=0.0, fingerprint="0000000000000000"),
        _frame(video_id=2, time=2.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=2, time=4.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=2, time=6.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=2, time=8.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=2, time=10.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=3, time=0.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=3, time=2.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=3, time=4.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=3, time=6.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=3, time=8.0, fingerprint="ffffffffffffffff"),
        _frame(video_id=3, time=10.0, fingerprint="ffffffffffffffff"),
    )
    builder = BuildSongShots()
    shots = builder.call(
        videos=(beach, sunset, hike), frames=frames, durations=(2.0, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0),
        max_distance=10, max_videos=2, refine=False, embeddings=embeddings,
    )
    used = set()
    for shot in shots:
        used.add(shot.video_path)
    assert len(shots) == 7
    assert hike.path in used
    assert len(used) == 3
