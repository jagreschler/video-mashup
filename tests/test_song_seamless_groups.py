import numpy as np

from song_pair_fakes import frames_for
from song_pair_fakes import video
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.find_seamless_score_group import FindSeamlessScoreGroup
from video_mashup.value_objects.frame_pair import FramePair
from video_mashup.value_objects.seamless_score_group import SeamlessScoreGroup

HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
MEDIUM = np.array([0.7, 0.714142842, 0.0, 0.0], dtype=np.float16).tobytes()


def _videos():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    return beach, sunset, (beach, sunset)


def _rows(*, blob):
    return ((0.0, blob), (2.0, blob), (4.0, blob), (6.0, blob))


def _plan(*, videos, embeddings, pair_uses, max_videos=2):
    builder = BuildSongShots()
    return builder.call(
        videos=videos, frames=frames_for(videos=videos), durations=(2.0, 2.0), max_distance=10,
        max_videos=max_videos, refine=False, embeddings=embeddings, pair_uses=pair_uses,
    )


def test_a_more_used_high_pair_wins_over_a_less_used_medium_pair() -> None:
    beach, sunset, videos = _videos()
    embeddings = {
        1: _rows(blob=HIGH),
        2: ((0.0, HIGH), (2.0, MEDIUM), (4.0, MEDIUM), (6.0, MEDIUM)),
    }
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 5}
    shots = _plan(videos=videos, embeddings=embeddings, pair_uses=saved)
    assert shots[0].transition_out.to_seconds == 0.0


def test_the_least_used_high_pair_wins_between_two_high_pairs() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    embeddings = {1: _rows(blob=HIGH), 2: _rows(blob=HIGH), 3: _rows(blob=HIGH)}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    shots = _plan(videos=videos, embeddings=embeddings, pair_uses=saved, max_videos=3)
    assert shots[1].video_path == hike.path
    assert shots[0].transition_out.to_seconds == 0.0


def test_the_least_used_medium_pair_is_used_when_no_high_pair_exists() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    embeddings = {1: _rows(blob=HIGH), 2: _rows(blob=MEDIUM), 3: _rows(blob=MEDIUM)}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    shots = _plan(videos=videos, embeddings=embeddings, pair_uses=saved, max_videos=3)
    assert len(shots) == 2
    assert shots[1].video_path == hike.path
    assert shots[0].transition_out.to_seconds == 0.0


def test_seamless_score_limits_keep_the_exact_group_edges() -> None:
    finder = FindSeamlessScoreGroup()
    just_under_high = float(np.nextafter(np.float32(0.85), np.float32(0.0)))
    just_under_medium = float(np.nextafter(np.float32(0.65), np.float32(0.0)))
    assert finder.call(score=0.85) is SeamlessScoreGroup.HIGH
    assert finder.call(score=just_under_high) is SeamlessScoreGroup.MEDIUM
    assert finder.call(score=0.65) is SeamlessScoreGroup.MEDIUM
    assert finder.call(score=just_under_medium) is SeamlessScoreGroup.LOW
