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
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.queries.find_song_shot_uses import FindSongShotUses
from video_mashup.value_objects.frame_pair import FramePair


def _library():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    return beach, sunset, videos, grouped_for(videos=videos), embeddings_for(videos=videos)


def _cut(*, finder, current, out_time, settings, other):
    return finder.call(
        current=current, out_time=out_time, videos=(other,), settings=settings, needed=2.0, shots=(),
    )


def _with_saved(*, videos, grouped, embeddings, saved):
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings)
    return replace(plain, pair_uses=saved)


def test_a_saved_count_makes_an_equal_embedding_cut_pick_the_other_landing() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    finder = FindSongEmbeddingCut()
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings)
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=plain, other=sunset)[1] == 0.0
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    counted = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=saved)
    other = _cut(finder=finder, current=beach, out_time=2.0, settings=counted, other=sunset)
    assert other[1] == 2.0


def test_a_saved_count_makes_an_equal_hash_cut_pick_the_other_landing() -> None:
    beach, sunset, videos, grouped, _embeddings = _library()
    finder = FindSongHashCut()
    plain = song_settings(videos=videos, grouped=grouped, embeddings={})
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=plain, other=sunset)[1] == 0.0
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    counted = _with_saved(videos=videos, grouped=grouped, embeddings={}, saved=saved)
    other = _cut(finder=finder, current=beach, out_time=2.0, settings=counted, other=sunset)
    assert other[1] == 2.0


def test_a_saved_count_applies_when_the_current_video_is_on_either_side() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    finder = FindSongEmbeddingCut()
    beach_saved = {FramePair(path_a=sunset.path, time_a=0.0, path_b=beach.path, time_b=2.0): 1}
    beach_settings = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=beach_saved)
    from_beach = _cut(finder=finder, current=beach, out_time=2.0, settings=beach_settings, other=sunset)
    sunset_saved = {FramePair(path_a=beach.path, time_a=0.0, path_b=sunset.path, time_b=0.0): 1}
    sunset_settings = _with_saved(videos=videos, grouped=grouped, embeddings=embeddings, saved=sunset_saved)
    from_sunset = _cut(finder=finder, current=sunset, out_time=0.0, settings=sunset_settings, other=beach)
    assert from_beach[1] == 2.0
    assert from_sunset[1] == 2.0


def test_a_less_used_pair_wins_over_a_better_match_that_still_passes() -> None:
    beach, sunset, videos, grouped, _embeddings = _library()
    high = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
    near = np.array([0.9, 0.435889894, 0.0, 0.0], dtype=np.float16).tobytes()
    embeddings = {
        1: ((0.0, high), (2.0, high), (4.0, high), (6.0, high)),
        2: ((0.0, high), (2.0, near), (4.0, near), (6.0, near)),
    }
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
    assert song_only == 1
    assert saved_only == 2
    assert song_only < saved_only


def test_planning_finishes_when_every_pair_has_saved_uses() -> None:
    beach, sunset, videos, _grouped, embeddings = _library()
    saved = {}
    for beach_time in (0.0, 2.0, 4.0, 6.0):
        for sunset_time in (0.0, 2.0, 4.0, 6.0):
            uses = 3
            if beach_time == 2.0 and sunset_time == 4.0:
                uses = 1
            saved[FramePair(path_a=beach.path, time_a=beach_time, path_b=sunset.path, time_b=sunset_time)] = uses
    builder = BuildSongShots()
    shots = builder.call(
        videos=videos, frames=frames_for(videos=videos), durations=(2.0, 2.0), max_distance=10,
        max_videos=2, refine=False, embeddings=embeddings, pair_uses=saved,
    )
    assert len(shots) == 2
    assert shots[0].transition_out.to_seconds == 4.0


def test_an_earlier_partner_does_not_block_a_new_partner() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    frames = frames_for(videos=videos)
    builder = BuildSongShots()
    first = builder.call(
        videos=videos, frames=frames, durations=(2.0, 2.0, 2.0), max_distance=10,
        max_videos=2, refine=False, embeddings=embeddings,
    )
    assert first[0].transition_out.to_seconds == 0.0
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    second = builder.call(
        videos=videos, frames=frames, durations=(2.0, 2.0, 2.0), max_distance=10,
        max_videos=2, refine=False, embeddings=embeddings, pair_uses=saved,
    )
    assert second[0].transition_out.to_seconds != 0.0
    assert pairs_are_unique(shots=second, videos=videos, grouped=grouped) is True
