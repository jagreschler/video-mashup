from pathlib import Path

import numpy as np

from scan_helpers import scan_folder
from song_pair_fakes import embeddings_for
from song_pair_fakes import frames_for
from song_pair_fakes import grouped_for
from song_pair_fakes import pairs_are_unique
from song_pair_fakes import song_settings
from song_pair_fakes import video
from video_builders import write_solid_video
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.build_song_shots import BuildSongShots
from video_mashup.queries.find_matched_pairs import FindMatchedPairs
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _pair(*, path_a, time_a, path_b, time_b):
    finder = FindMatchedPairs()
    return finder._pair(path_a=path_a, time_a=time_a, path_b=path_b, time_b=time_b)


def _library():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    return beach, sunset, videos, grouped_for(videos=videos), embeddings_for(videos=videos)


def _cut(*, finder, current, out_time, settings, other):
    return finder.call(
        current=current, out_time=out_time, videos=(other,), settings=settings, needed=2.0, shots=(),
    )

def test_a_saved_count_makes_an_equal_embedding_cut_pick_the_other_landing() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    finder = FindSongEmbeddingCut()
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, pair_uses={})
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=plain, other=sunset)[1] == 0.0
    saved = {_pair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    counted = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, pair_uses=saved)
    other = _cut(finder=finder, current=beach, out_time=2.0, settings=counted, other=sunset)
    assert other[1] == 2.0

def test_a_saved_count_makes_an_equal_hash_cut_pick_the_other_landing() -> None:
    beach, sunset, videos, grouped, _embeddings = _library()
    finder = FindSongHashCut()
    plain = song_settings(videos=videos, grouped=grouped, embeddings={}, pair_uses={})
    assert _cut(finder=finder, current=beach, out_time=2.0, settings=plain, other=sunset)[1] == 0.0
    saved = {_pair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    counted = song_settings(videos=videos, grouped=grouped, embeddings={}, pair_uses=saved)
    other = _cut(finder=finder, current=beach, out_time=2.0, settings=counted, other=sunset)
    assert other[1] == 2.0

def test_a_saved_count_applies_when_the_current_video_is_on_either_side() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    finder = FindSongEmbeddingCut()
    beach_saved = {_pair(path_a=sunset.path, time_a=0.0, path_b=beach.path, time_b=2.0): 1}
    beach_settings = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, pair_uses=beach_saved)
    from_beach = _cut(finder=finder, current=beach, out_time=2.0, settings=beach_settings, other=sunset)
    sunset_saved = {_pair(path_a=beach.path, time_a=0.0, path_b=sunset.path, time_b=0.0): 1}
    sunset_settings = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, pair_uses=sunset_saved)
    from_sunset = _cut(finder=finder, current=sunset, out_time=0.0, settings=sunset_settings, other=beach)
    assert from_beach[1] == 2.0
    assert from_sunset[1] == 2.0

def test_a_less_used_pair_wins_over_a_better_match_that_still_passes() -> None:
    beach, sunset, videos, grouped, embeddings = _library()
    high = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
    near = np.array([0.8, 0.6, 0.0, 0.0], dtype=np.float16).tobytes()
    embeddings = {
        1: ((0.0, high), (2.0, high), (4.0, high), (6.0, high)),
        2: ((0.0, high), (2.0, near), (4.0, near), (6.0, near)),
    }
    saved = {_pair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    settings = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, pair_uses=saved)
    finder = FindSongEmbeddingCut()
    found = _cut(finder=finder, current=beach, out_time=2.0, settings=settings, other=sunset)
    assert found[1] == 2.0

def test_planning_finishes_when_every_pair_has_saved_uses() -> None:
    beach, sunset, videos, _grouped, embeddings = _library()
    saved = {}
    for beach_time in (0.0, 2.0, 4.0, 6.0):
        for sunset_time in (0.0, 2.0, 4.0, 6.0):
            uses = 3
            if beach_time == 2.0 and sunset_time == 4.0:
                uses = 1
            saved[_pair(path_a=beach.path, time_a=beach_time, path_b=sunset.path, time_b=sunset_time)] = uses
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
    saved = {_pair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    second = builder.call(
        videos=videos, frames=frames, durations=(2.0, 2.0, 2.0), max_distance=10,
        max_videos=2, refine=False, embeddings=embeddings, pair_uses=saved,
    )
    assert second[0].transition_out.to_seconds != 0.0
    assert pairs_are_unique(shots=second, videos=videos, grouped=grouped) is True

def _plan_song(*, db_path: Path, output: Path):
    planner = PlanMashup()
    return planner.call(
        db_path=str(db_path), output_path=str(output), video_names=(), target_length=6.0,
        min_shot=2.0, max_shot=2.0, max_distance=10, refine=False, max_videos=2,
        song_name="beach-vibe", shot_durations=(2.0, 2.0, 2.0), fill_matches=False,
    )

def test_a_second_saved_song_plan_uses_pairs_the_first_did_not(tmp_path: Path) -> None:
    folder = tmp_path / "videos"
    folder.mkdir()
    write_solid_video(path=folder / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=folder / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=folder, db_path=db_path)
    song = SongCuts(
        name="beach-vibe", source_path=str(folder / "beach.mp4"), audio_path=None,
        duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
    )
    SongLibrary(path=str(db_path)).save(song=song)
    first = _plan_song(db_path=db_path, output=tmp_path / "first.json")
    counts = PairUseCounts(path=str(db_path))
    after_first = counts.load()
    second = _plan_song(db_path=db_path, output=tmp_path / "second.json")
    finder = FindMatchedPairs()
    first_pairs = set(finder.call(shots=first.shots, db_path=str(db_path)))
    second_pairs = set(finder.call(shots=second.shots, db_path=str(db_path)))
    assert len(second_pairs - first_pairs) > 0
    assert len(counts.load()) > len(after_first)

