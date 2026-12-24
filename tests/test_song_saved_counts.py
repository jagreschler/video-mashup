from dataclasses import replace

import numpy as np

from song_pair_fakes import embeddings_for
from song_pair_fakes import frames_for
from song_pair_fakes import grouped_for
from song_pair_fakes import pairs_are_unique
from song_pair_fakes import shot
from song_pair_fakes import song_settings
from song_pair_fakes import video
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.find_seamless_score_group import FindSeamlessScoreGroup
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.value_objects.frame_pair import FramePair
from video_mashup.value_objects.seamless_score_group import SeamlessScoreGroup

HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
MEDIUM = np.array([0.7, 0.714142842, 0.0, 0.0], dtype=np.float16).tobytes()
NEAR = np.array([0.9, 0.435889894, 0.0, 0.0], dtype=np.float16).tobytes()

def _library():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    return beach, sunset, videos, grouped_for(videos=videos), embeddings_for(videos=videos)

def _rows(*, blob):
    return ((0.0, blob), (2.0, blob), (4.0, blob), (6.0, blob))


def _cut(*, finder, current, out_time, settings, other):
    return finder.call(
        current=current, out_time=out_time, videos=(other,), settings=settings, needed=2.0, shots=(),
    )


def _with_saved(*, videos, grouped, embeddings, saved):
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings)
    return replace(plain, pair_uses=saved)


def _plan(*, videos, embeddings, pair_uses, durations=(2.0, 2.0)):
    builder = BuildSongShots()
    return builder.call(
        videos=videos, frames=frames_for(videos=videos), durations=durations, max_distance=10,
        max_videos=2, refine=False, embeddings=embeddings, pair_uses=pair_uses,
    )


def test_a_saved_count_makes_an_equal_embedding_cut_pick_the_other_landing() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    finder = FindSongEmbeddingCut()
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings)
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=plain, other=sunset)[1] == 0.0
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    counted = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=saved)
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=counted, other=sunset)[1] == 2.0

def test_a_saved_count_makes_an_equal_hash_cut_pick_the_other_landing() -> None:
    beach, sunset, videos, grouped, _embeddings = _library()
    finder = FindSongHashCut()
    plain = song_settings(videos=videos, grouped=grouped, embeddings={})
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=plain, other=sunset)[1] == 0.0
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    counted = _with_saved(videos=videos, grouped=grouped, embeddings={}, saved=saved)
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=counted, other=sunset)[1] == 2.0

def test_a_saved_count_applies_when_the_current_video_is_on_either_side() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    finder = FindSongEmbeddingCut()
    beach_saved = {FramePair(path_a=sunset.path, time_a=0.0, path_b=beach.path, time_b=2.0): 1}
    beach_settings = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=beach_saved)
    sunset_saved = {FramePair(path_a=beach.path, time_a=0.0, path_b=sunset.path, time_b=0.0): 1}
    sunset_settings = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=sunset_saved)
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=beach_settings, other=sunset)[1] == 2.0
    assert _cut(finder=finder, current=sunset, out_time=0.0, settings=sunset_settings, other=beach)[1] == 2.0

def test_a_less_used_pair_wins_over_a_better_match_that_still_passes() -> None:
    beach, sunset, videos, grouped, _embeddings = _library()
    embeddings = {1: _rows(blob=HIGH), 2: ((0.0, HIGH), (2.0, NEAR), (4.0, NEAR), (6.0, NEAR))}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    settings = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=saved)
    finder = FindSongEmbeddingCut()
    found = _cut(finder=finder, current=beach, out_time=2.0, settings=settings, other=sunset)
    assert found[1] == 2.0

def test_a_pair_used_once_in_this_song_beats_a_pair_saved_twice() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    saved = {FramePair(path_a=sunset.path, time_a=4.0, path_b=beach.path, time_b=2.0): 2}
    settings = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=saved)
    shots = (shot(index=0, path=sunset.path, start=0.0, duration=2.0, to_seconds=2.0),)
    reader = FindSongShotUses()
    uses = reader.call(shots=shots, settings=settings, current_path=beach.path, out_time=2.0)
    song_only = uses.uses_of(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=2.0)
    saved_only = uses.uses_of(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=4.0)
    assert song_only == 1 and saved_only == 2 and song_only < saved_only

def test_planning_finishes_when_every_pair_has_saved_uses() -> None:
    beach, sunset, videos, _grouped, embeddings = _library()
    saved = {}
    for beach_time in (0.0, 2.0, 4.0, 6.0):
        for sunset_time in (0.0, 2.0, 4.0, 6.0):
            uses = 3
            if beach_time == 2.0 and sunset_time == 4.0:
                uses = 1
            saved[FramePair(path_a=beach.path, time_a=beach_time, path_b=sunset.path, time_b=sunset_time)] = uses
    shots = _plan(videos=videos, embeddings=embeddings, pair_uses=saved)
    assert len(shots) == 2
    assert shots[0].transition_out.to_seconds == 4.0

def test_an_earlier_partner_does_not_block_a_new_partner() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    first = _plan(videos=videos, embeddings=embeddings, pair_uses=None, durations=(2.0, 2.0, 2.0))
    assert first[0].transition_out.to_seconds == 0.0
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    second = _plan(videos=videos, embeddings=embeddings, pair_uses=saved, durations=(2.0, 2.0, 2.0))
    assert second[0].transition_out.to_seconds != 0.0
    assert pairs_are_unique(shots=second, videos=videos, grouped=grouped) is True

def test_a_more_used_high_pair_wins_over_a_less_used_medium_pair() -> None:
    beach, sunset, videos, _grouped, _embeddings = _library()
    embeddings = {1: _rows(blob=HIGH), 2: ((0.0, HIGH), (2.0, MEDIUM), (4.0, MEDIUM), (6.0, MEDIUM))}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 5}
    shots = _plan(videos=videos, embeddings=embeddings, pair_uses=saved)
    assert shots[0].transition_out.to_seconds == 0.0

def test_the_least_used_high_pair_wins_between_two_high_pairs() -> None:
    beach, sunset, videos, _grouped, _embeddings = _library()
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    shots = _plan(videos=videos, embeddings={1: _rows(blob=HIGH), 2: _rows(blob=HIGH)}, pair_uses=saved)
    assert shots[0].transition_out.to_seconds == 2.0

def test_the_least_used_medium_pair_is_used_when_no_high_pair_exists() -> None:
    beach, sunset, videos, _grouped, _embeddings = _library()
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    shots = _plan(videos=videos, embeddings={1: _rows(blob=HIGH), 2: _rows(blob=MEDIUM)}, pair_uses=saved)
    assert len(shots) == 2
    assert shots[0].transition_out.to_seconds == 2.0

def test_seamless_score_limits_keep_the_exact_group_edges() -> None:
    finder = FindSeamlessScoreGroup()
    just_under_high = float(np.nextafter(np.float32(0.85), np.float32(0.0)))
    just_under_medium = float(np.nextafter(np.float32(0.65), np.float32(0.0)))
    assert finder.call(score=0.85) is SeamlessScoreGroup.HIGH
    assert finder.call(score=just_under_high) is SeamlessScoreGroup.MEDIUM
    assert finder.call(score=0.65) is SeamlessScoreGroup.MEDIUM
    assert finder.call(score=just_under_medium) is SeamlessScoreGroup.LOW
