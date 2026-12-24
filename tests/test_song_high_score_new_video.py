import numpy as np

from song_pair_fakes import frames_for
from song_pair_fakes import video
from video_mashup.queries.build_song_shots import BuildSongShots

BEACH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
MEDIUM = np.array([0.7, 0.714142842, 0.0, 0.0], dtype=np.float16).tobytes()
STAMPS = (0.0, 2.0, 4.0, 6.0)


def _rows(*, blob):
    rows = []
    for stamp in STAMPS:
        rows.append((stamp, blob))
    return tuple(rows)


def _plan(*, videos, embeddings):
    builder = BuildSongShots()
    return builder.call(
        videos=videos, frames=frames_for(videos=videos, stamps=STAMPS),
        durations=(2.0, 2.0, 2.0), max_distance=10, max_videos=2, refine=False,
        embeddings=embeddings,
    )


def _videos():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    hike = video(video_id=2, name="hike.mp4", duration=8.0)
    sunset = video(video_id=3, name="sunset.mp4", duration=8.0)
    return beach, hike, sunset, (beach, hike, sunset)


def test_a_new_high_score_beats_a_current_medium_score() -> None:
    beach, hike, sunset, videos = _videos()
    embeddings = {
        1: _rows(blob=BEACH),
        2: ((0.0, BEACH), (2.0, MEDIUM), (4.0, MEDIUM), (6.0, MEDIUM)),
        3: _rows(blob=MEDIUM),
    }
    shots = _plan(videos=videos, embeddings=embeddings)
    assert shots[1].video_path == hike.path
    assert shots[2].video_path == sunset.path


def test_a_current_high_score_beats_a_new_high_score() -> None:
    beach, hike, sunset, videos = _videos()
    embeddings = {
        1: _rows(blob=BEACH),
        2: _rows(blob=BEACH),
        3: _rows(blob=BEACH),
    }
    shots = _plan(videos=videos, embeddings=embeddings)
    assert shots[1].video_path == hike.path
    assert shots[2].video_path == beach.path


def test_a_current_medium_score_is_kept_when_no_high_score_exists() -> None:
    beach, hike, sunset, videos = _videos()
    embeddings = {
        1: _rows(blob=BEACH),
        2: ((0.0, BEACH), (2.0, MEDIUM), (4.0, MEDIUM), (6.0, MEDIUM)),
        3: _rows(blob=BEACH),
    }
    shots = _plan(videos=videos, embeddings=embeddings)
    assert shots[1].video_path == hike.path
    assert shots[2].video_path == beach.path
