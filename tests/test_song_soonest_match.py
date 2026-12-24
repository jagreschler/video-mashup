from dataclasses import replace

import numpy as np

from song_pair_fakes import grouped_for
from song_pair_fakes import shot
from song_pair_fakes import song_settings
from song_pair_fakes import video
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.value_objects.frame_pair import FramePair

HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
HIGH_NEAR = np.array([0.9, 0.435889894, 0.0, 0.0], dtype=np.float16).tobytes()
MEDIUM = np.array([0.7, 0.714142842, 0.0, 0.0], dtype=np.float16).tobytes()


def _found(*, sunset_rows, shots=(), pair_uses=None, stamps=(0.0, 2.0, 4.0, 6.0)):
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    embeddings = {1: ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (6.0, HIGH)), 2: sunset_rows}
    settings = song_settings(
        videos=videos, grouped=grouped_for(videos=videos, stamps=stamps), embeddings=embeddings,
    )
    if pair_uses is not None:
        settings = replace(settings, pair_uses=pair_uses)
    finder = FindSongEmbeddingCut()
    return finder.call(
        current=beach, out_time=2.0, videos=(sunset,), settings=settings, needed=2.0, shots=shots,
    )


def test_a_near_match_beats_a_far_match_with_the_same_score() -> None:
    sunset_rows = ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (6.0, HIGH))
    shots = (
        shot(index=1, path="/videos/sunset.mp4", start=0.0, duration=6.0, to_seconds=0.0),
        shot(index=2, path="/videos/sunset.mp4", start=0.0, duration=2.0, to_seconds=None),
    )
    found = _found(sunset_rows=sunset_rows, shots=shots)
    assert found[1] == 2.0


def test_a_near_high_match_beats_a_far_higher_high_match() -> None:
    sunset_rows = ((0.0, HIGH_NEAR), (2.0, HIGH_NEAR), (4.0, HIGH), (6.0, HIGH))
    found = _found(sunset_rows=sunset_rows)
    assert found[1] == 0.0


def test_a_far_high_match_still_beats_a_near_medium_match() -> None:
    sunset_rows = ((0.0, MEDIUM), (2.0, MEDIUM), (4.0, HIGH), (6.0, HIGH))
    found = _found(sunset_rows=sunset_rows)
    assert found[1] == 4.0


def test_a_sooner_more_used_pair_beats_a_farther_less_used_pair() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    sunset_rows = ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (6.0, HIGH))
    pair_uses = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 3}
    found = _found(sunset_rows=sunset_rows, pair_uses=pair_uses)
    assert found[1] == 0.0


def test_a_less_used_pair_wins_when_two_videos_skip_the_same_footage() -> None:
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    rows = ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (6.0, HIGH))
    embeddings = {1: rows, 2: rows, 3: rows}
    settings = song_settings(
        videos=videos, grouped=grouped_for(videos=videos), embeddings=embeddings,
    )
    pair_uses = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 3}
    settings = replace(settings, pair_uses=pair_uses)
    finder = FindSongEmbeddingCut()
    found = finder.call(
        current=beach, out_time=2.0, videos=(sunset, hike), settings=settings, needed=2.0, shots=(),
    )
    assert found[0].path == hike.path
    assert found[1] == 0.0


def test_a_returning_video_measures_skipped_footage_from_its_last_shot() -> None:
    sunset_rows = ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (5.0, HIGH_NEAR), (6.0, HIGH))
    shots = (
        shot(index=1, path="/videos/sunset.mp4", start=2.0, duration=2.0, to_seconds=6.0),
    )
    found = _found(sunset_rows=sunset_rows, shots=shots, stamps=(0.0, 2.0, 4.0, 5.0, 6.0))
    assert found[1] == 5.0
