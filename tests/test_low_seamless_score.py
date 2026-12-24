import numpy as np

from song_pair_fakes import grouped_for
from song_pair_fakes import pairs_are_unique
from song_pair_fakes import video
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.value_objects.frame_pair import FramePair
from video_mashup.value_objects.stored_frame import StoredFrame

HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
LOW = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float16).tobytes()
NEAR = np.array([0.8, 0.6, 0.0, 0.0], dtype=np.float16).tobytes()
SIDE = np.array([0.0, 0.0, 1.0, 0.0], dtype=np.float16).tobytes()
OTHER = np.array([0.0, 0.0, 0.0, 1.0], dtype=np.float16).tobytes()
MID = np.array([0.6, 0.8, 0.0, 0.0], dtype=np.float16).tobytes()
WIDE = np.array([0.55, -0.2, 0.55, 0.55], dtype=np.float16).tobytes()
OPPOSITE_A = np.array(
    [-1.798828125, -1.498046875, -0.10943603515625, -0.65478515625], dtype=np.float16,
).tobytes()
OPPOSITE_B = np.array(
    [1.798828125, 1.498046875, 0.10943603515625, 0.65478515625], dtype=np.float16,
).tobytes()
STAMPS = (0.0, 2.0, 4.0, 6.0)


def _videos():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    return beach, sunset, (beach, sunset)


def _rows(*, blob):
    rows = []
    for stamp in STAMPS:
        rows.append((stamp, blob))
    return tuple(rows)


def _embeddings(*, beach_rows, sunset_rows):
    return {1: tuple(beach_rows), 2: tuple(sunset_rows)}


def _frames(*, videos):
    frames = []
    prints = {1: "0000000000000000", 2: "ffffffffffffffff", 3: "0f0f0f0f0f0f0f0f"}
    for item in videos:
        for stamp in STAMPS:
            frames.append(StoredFrame(video_id=item.id, time=stamp, fingerprint=prints[item.id]))
    return tuple(frames)


def _plan(*, videos, embeddings, pair_uses=None, durations=(2.0, 2.0, 2.0), max_videos=2):
    builder = BuildSongShots()
    return builder.call(
        videos=videos, frames=_frames(videos=videos), durations=durations, max_distance=10,
        max_videos=max_videos, refine=False, embeddings=embeddings, pair_uses=pair_uses,
    )


def test_a_song_with_no_pair_at_the_limit_finishes_on_a_low_pair() -> None:
    _beach, _sunset, videos = _videos()
    embeddings = _embeddings(beach_rows=_rows(blob=HIGH), sunset_rows=_rows(blob=LOW))
    shots = _plan(videos=videos, embeddings=embeddings)
    assert len(shots) == 3
    assert shots[0].transition_out is not None


def test_opposite_vectors_just_under_minus_one_can_still_finish() -> None:
    _beach, _sunset, videos = _videos()
    embeddings = _embeddings(beach_rows=_rows(blob=OPPOSITE_A), sunset_rows=_rows(blob=OPPOSITE_B))
    shots = _plan(videos=videos, embeddings=embeddings, durations=(2.0, 2.0))
    assert shots[0].transition_out is not None


def test_a_low_pair_is_not_picked_when_a_pair_at_the_limit_exists() -> None:
    _beach, _sunset, videos = _videos()
    sunset_rows = ((0.0, LOW), (2.0, NEAR), (4.0, NEAR), (6.0, NEAR))
    embeddings = _embeddings(beach_rows=_rows(blob=HIGH), sunset_rows=sunset_rows)
    shots = _plan(videos=videos, embeddings=embeddings, durations=(2.0, 2.0))
    assert shots[0].transition_out.to_seconds == 2.0


def test_the_second_walk_still_takes_a_pair_at_the_limit() -> None:
    beach, sunset, videos = _videos()
    beach_rows = ((0.0, LOW), (2.0, HIGH), (4.0, SIDE), (6.0, OTHER))
    sunset_rows = ((0.0, SIDE), (2.0, MID), (4.0, LOW), (6.0, OTHER))
    embeddings = _embeddings(beach_rows=beach_rows, sunset_rows=sunset_rows)
    saved = {
        FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1,
        FramePair(path_a=beach.path, time_a=0.0, path_b=sunset.path, time_b=4.0): 2,
    }
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    embeddings = _embeddings(beach_rows=beach_rows, sunset_rows=sunset_rows)
    embeddings[3] = ((0.0, WIDE), (2.0, WIDE), (4.0, WIDE), (6.0, WIDE))
    shots = _plan(
        videos=videos, embeddings=embeddings, pair_uses=saved, durations=(2.0, 2.0, 2.0), max_videos=3,
    )
    assert shots[1].video_path == hike.path
    assert shots[0].transition_out.to_seconds == 0.0
    assert shots[2].video_path == sunset.path
    assert shots[1].transition_out.to_seconds == 0.0


def test_the_less_used_low_pair_wins() -> None:
    beach, sunset, _videos_pair = _videos()
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    embeddings = {1: _rows(blob=HIGH), 2: _rows(blob=LOW), 3: _rows(blob=WIDE)}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    shots = _plan(
        videos=videos, embeddings=embeddings, pair_uses=saved, durations=(2.0, 2.0), max_videos=3,
    )
    assert shots[1].video_path == hike.path
    assert shots[0].transition_out.to_seconds == 0.0


def test_low_pairs_still_keep_unique_frame_number_pairs() -> None:
    _beach, _sunset, videos = _videos()
    embeddings = _embeddings(beach_rows=_rows(blob=HIGH), sunset_rows=_rows(blob=LOW))
    shots = _plan(videos=videos, embeddings=embeddings, durations=(2.0, 2.0, 2.0, 2.0))
    grouped = grouped_for(videos=videos)
    assert pairs_are_unique(shots=shots, videos=videos, grouped=grouped) is True
