from dataclasses import replace
from pathlib import Path
import numpy as np
from scan_helpers import scan_folder
from song_pair_fakes import embeddings_for
from song_pair_fakes import grouped_for
from song_pair_fakes import saved_cut
from song_pair_fakes import song_settings
from song_pair_fakes import video
from video_builders import write_solid_video
from video_mashup.commands.plan_mashup import PlanMashup
from video_mashup.queries.find_cached_refined_cut import FindCachedRefinedCut
from video_mashup.queries.find_matched_pairs import FindMatchedPairs
from video_mashup.queries.find_song_embedding_cut import FindSongEmbeddingCut
from video_mashup.queries.find_song_hash_cut import FindSongHashCut
from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.frame_pair import FramePair
from video_mashup.value_objects.refined_cut import RefinedCut
from video_mashup.value_objects.song_cuts import SongCuts
HIGH = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
NEAR = np.array([0.9, 0.435889894, 0.0, 0.0], dtype=np.float16).tobytes()
def _library():
    beach = video(video_id=1, name="beach.mp4", duration=8.0)
    sunset = video(video_id=2, name="sunset.mp4", duration=8.0)
    videos = (beach, sunset)
    return beach, sunset, videos, grouped_for(videos=videos), embeddings_for(videos=videos)


def _cut(*, finder, current, out_time, settings, other):
    return finder.call(
        current=current, out_time=out_time, videos=(other,), settings=settings, needed=2.0, shots=(),
    )


def _settings(*, videos, grouped, embeddings, refined_cuts, saved):
    plain = song_settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined_cuts)
    return replace(plain, pair_uses=saved)
def _equal_skip():
    beach, sunset, _videos, _grouped, _embeddings = _library()
    hike = video(video_id=3, name="hike.mp4", duration=8.0)
    videos = (beach, sunset, hike)
    rows = ((0.0, HIGH), (2.0, HIGH), (4.0, HIGH), (6.0, HIGH))
    embeddings = {1: rows, 2: rows, 3: ((0.0, NEAR), (2.0, NEAR), (4.0, NEAR), (6.0, NEAR))}
    return beach, sunset, hike, videos, grouped_for(videos=videos), embeddings
def test_a_saved_refined_embedding_cut_counts_the_frame_that_would_play() -> None:
    beach, sunset, hike, videos, grouped, embeddings = _equal_skip()
    cut = saved_cut(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=0.0, refined_in=2.0)
    refined = {(beach.path, sunset.path, 2.0, 0.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=2.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined, saved=saved)
    found = FindSongEmbeddingCut().call(
        current=beach, out_time=2.0, videos=(sunset, hike), settings=settings, needed=2.0, shots=(),
    )
    assert found[0].path == hike.path


def test_a_saved_refined_hash_cut_counts_the_frame_that_would_play() -> None:
    beach, sunset, videos, grouped, _embeddings = _library()
    cut = saved_cut(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=0.0, refined_in=2.0)
    refined = {(beach.path, sunset.path, 2.0, 0.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=2.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings={}, refined_cuts=refined, saved=saved)
    finder = FindSongHashCut()
    found = _cut(finder=finder, current=beach, out_time=2.0, settings=settings, other=sunset)
    assert found[1] != 0.0


def test_a_saved_refined_cut_counts_the_played_frame_in_the_other_direction() -> None:
    beach, sunset, hike, videos, grouped, embeddings = _equal_skip()
    cut = RefinedCut(
        path_a=sunset.path, path_b=beach.path, coarse_out=0.0, coarse_in=2.0, refined_out=2.0, refined_in=2.0, similarity=0.9,
    )
    refined = {(sunset.path, beach.path, 0.0, 2.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=2.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined, saved=saved)
    found = FindSongEmbeddingCut().call(
        current=beach, out_time=2.0, videos=(sunset, hike), settings=settings, needed=2.0, shots=(),
    )
    assert found[0].path == hike.path


def test_a_reverse_refined_cut_lookup_returns_the_asked_order() -> None:
    beach, sunset, _videos, _grouped, _embeddings = _library()
    cut = RefinedCut(
        path_a=sunset.path, path_b=beach.path, coarse_out=0.0, coarse_in=2.0, refined_out=0.4, refined_in=2.2, similarity=0.9,
    )
    refined = {(sunset.path, beach.path, 0.0, 2.0): cut}
    found = FindCachedRefinedCut().call(
        refined_cuts=refined, path_a=beach.path, path_b=sunset.path, time_a=2.0, time_b=0.0,
    )
    assert (found.path_a, found.path_b, found.coarse_out, found.coarse_in) == (beach.path, sunset.path, 2.0, 0.0)
    assert (found.refined_out, found.refined_in) == (2.2, 0.4)


def test_a_refined_cut_that_leaves_too_little_footage_counts_the_landing() -> None:
    beach, sunset, hike, videos, grouped, embeddings = _equal_skip()
    cut = saved_cut(path_a=beach.path, path_b=sunset.path, coarse_out=2.0, coarse_in=0.0, refined_in=6.5)
    refined = {(beach.path, sunset.path, 2.0, 0.0): cut}
    saved = {FramePair(path_a=beach.path, time_a=2.0, path_b=sunset.path, time_b=0.0): 1}
    settings = _settings(videos=videos, grouped=grouped, embeddings=embeddings, refined_cuts=refined, saved=saved)
    found = FindSongEmbeddingCut().call(
        current=beach, out_time=2.0, videos=(sunset, hike), settings=settings, needed=2.0, shots=(),
    )
    assert found[0].path == hike.path


def _plan_song(*, db_path: Path, output: Path):
    planner = PlanMashup()
    return planner.call(
        db_path=str(db_path), output_path=str(output), video_names=(), target_length=6.0,
        min_shot=2.0, max_shot=2.0, max_distance=10, refine=False, max_videos=2,
        song_name="beach-vibe", shot_durations=(2.0, 2.0, 2.0), fill_matches=False,
    )


def test_a_second_song_plan_with_saved_refined_cuts_uses_pairs_the_first_did_not(tmp_path: Path) -> None:
    folder = tmp_path / "videos"
    folder.mkdir()
    write_solid_video(path=folder / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=folder / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=folder, db_path=db_path)
    song = SongCuts(
        name="beach-vibe", source_path=str(folder / "beach.mp4"), audio_path=None, duration_seconds=6.0,
        cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
    )
    SongLibrary(path=str(db_path)).save(song=song)
    beach = str(folder / "beach.mp4")
    sunset = str(folder / "sunset.mp4")
    cache = RefinedCutCache(path=str(db_path))
    cache.save(cut=RefinedCut(
        path_a=beach, path_b=sunset, coarse_out=2.0, coarse_in=0.0, refined_out=2.0, refined_in=2.0, similarity=0.9,
    ))
    first = _plan_song(db_path=db_path, output=tmp_path / "first.json")
    counts = PairUseCounts(path=str(db_path))
    after_first = counts.load()
    second = _plan_song(db_path=db_path, output=tmp_path / "second.json")
    finder = FindMatchedPairs()
    first_pairs = set(finder.call(shots=first.shots, db_path=str(db_path)))
    second_pairs = set(finder.call(shots=second.shots, db_path=str(db_path)))
    assert first.shots[0].transition_out.to_seconds == 2.0
    assert second.shots[0].transition_out.to_seconds != 2.0
    assert len(second_pairs - first_pairs) > 0
    assert len(counts.load()) > len(after_first)
