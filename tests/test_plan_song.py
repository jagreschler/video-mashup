import json
import random
from pathlib import Path

import pytest

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from song_cut_helpers import save_song_cuts
from video_mashup.queries.find_song_by_query import FindSongByQuery
from video_mashup.queries.find_song_durations import FindSongDurations
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _song(*, name: str, source_path: str, cuts: tuple[float, ...] = (2.0, 4.0), duration: float = 6.0) -> SongCuts:
    return SongCuts(
        name=name, source_path=source_path, audio_path=None, duration_seconds=duration,
        cuts=cuts, created_at="2026-01-01T00:00:00+00:00",
    )


def _library(tmp_path: Path, songs: tuple[SongCuts, ...]) -> SongLibrary:
    library = SongLibrary(path=str(tmp_path / "fingerprints.sqlite3"))
    for song in songs:
        library.save(song=song)
    return library


def test_find_song_matches_exact_name_path_and_normalized_words(tmp_path: Path) -> None:
    library = _library(
        tmp_path,
        (
            _song(name="2020-05-01-artist-sunset-drive-v1", source_path="/videos/sunset-v1.mp4"),
            _song(name="beach-vibe", source_path="/videos/beach-vibe.mp4"),
        ),
    )
    finder = FindSongByQuery()
    exact = finder.call(songs=library, query="Beach-Vibe")
    assert exact.name == "beach-vibe"
    by_path = finder.call(songs=library, query="/videos/sunset-v1.mp4")
    assert by_path.name == "2020-05-01-artist-sunset-drive-v1"
    partial = finder.call(songs=library, query="the sunset drive v1")
    assert partial.name == "2020-05-01-artist-sunset-drive-v1"


def test_find_song_lists_ambiguous_matches_and_supports_random(tmp_path: Path) -> None:
    library = _library(
        tmp_path,
        (
            _song(name="2020-05-01-artist-sunset-drive-v1", source_path="/videos/sunset-v1.mp4"),
            _song(name="2021-06-15-artist-sunset-drive-v2", source_path="/videos/sunset-v2.mp4"),
            _song(name="city-lights", source_path="/videos/city-lights.mp4"),
        ),
    )
    finder = FindSongByQuery()
    with pytest.raises(ValueError) as ambiguous:
        finder.call(songs=library, query="sunset drive")
    message = str(ambiguous.value)
    assert "2020-05-01-artist-sunset-drive-v1" in message
    assert "2021-06-15-artist-sunset-drive-v2" in message
    picked = finder.call(songs=library, query="random", rng=random.Random(0))
    assert picked.name in {"2020-05-01-artist-sunset-drive-v1", "2021-06-15-artist-sunset-drive-v2", "city-lights"}
    with pytest.raises(ValueError) as missing:
        finder.call(songs=library, query="hike")
    assert "scan-song" in str(missing.value)


def test_song_durations_merge_a_short_trailing_sliver(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    save_song_cuts(db_path=db_path, song=_song(name="beach-vibe", source_path="/videos/beach-vibe.mp4", cuts=(2.0, 4.0), duration=4.3))
    save_song_cuts(db_path=db_path, song=_song(name="city-lights", source_path="/videos/city-lights.mp4", cuts=(2.0, 4.0), duration=6.0))
    library = SongLibrary(path=str(db_path))
    library.save(song=_song(name="hike", source_path="/videos/hike.mp4", cuts=(), duration=5.0))
    finder = FindSongDurations()
    assert finder.call(db_path=str(db_path), song_name="beach-vibe") == (2.0, 2.3)
    assert finder.call(db_path=str(db_path), song_name="city-lights") == (2.0, 2.0, 2.0)
    assert finder.call(db_path=str(db_path), song_name="hike") == (5.0,)


def test_plan_song_writes_matching_shot_durations_and_song_name(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    save_song_cuts(
        db_path=db_path,
        song=_song(name="beach-vibe", source_path=str(videos / "beach.mp4"), cuts=(2.0, 4.0), duration=6.0),
    )
    output = tmp_path / "mashup.json"
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--song", "beach vibe", "--no-refine", "--max-videos", "4"],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    assert plan["song_name"] == "beach-vibe"
    durations = []
    for shot in plan["shots"]:
        durations.append(shot["duration_seconds"])
    assert durations == [2.0, 2.0, 2.0]
    plain = run_cli(["plan", "--db", str(db_path), "--output", str(tmp_path / "plain.json"), "--target-length", "6", "--no-refine"])
    assert plain.returncode == 0, plain.stderr
    plain_plan = json.loads((tmp_path / "plain.json").read_text())
    assert "song_name" not in plain_plan
