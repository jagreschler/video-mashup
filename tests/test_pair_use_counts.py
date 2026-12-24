import json
import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _library(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "ocean.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    library = SongLibrary(path=str(db_path))
    library.save(song=SongCuts(
        name="beach-vibe", source_path=str(videos / "beach.mp4"), audio_path=None,
        duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
    ))
    return db_path


def _plan(db_path: Path, output: Path, extra: list[str]) -> dict:
    arguments = ["plan", "--db", str(db_path), "--output", str(output), "--no-refine", "--max-videos", "4"]
    arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def _counts(db_path: Path) -> dict:
    reader = PairUseCounts(path=str(db_path))
    return reader.load()


def _expected(plan: dict) -> dict:
    counts = {}
    shots = plan["shots"]
    index = 0
    while index < len(shots) - 1:
        shot = shots[index]
        following = shots[index + 1]
        index = index + 1
        if shot.get("recap") is True or following.get("recap") is True:
            continue
        transition = shot["transition_out"]
        if transition is None or transition["type"] != "match":
            continue
        pair = tuple(sorted((shot["video_path"], following["video_path"])))
        counts[pair] = counts.get(pair, 0) + 1
    return counts


def _mashup_rows(db_path: Path) -> int:
    connection = sqlite3.connect(db_path)
    row = connection.execute("SELECT COUNT(*) FROM mashups").fetchone()
    connection.close()
    return int(row[0])


def test_saving_a_song_mashup_counts_each_matched_pair(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    plan = _plan(db_path, tmp_path / "song.json", ["--song", "beach-vibe"])
    expected = _expected(plan)
    assert len(expected) > 0
    assert _counts(db_path) == expected
    for path_a, path_b in expected:
        assert path_a < path_b


def test_a_second_mashup_adds_to_the_saved_pair_counts(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    first = _plan(db_path, tmp_path / "first.json", ["--song", "beach-vibe"])
    folder = tmp_path / "batch"
    result = run_cli([
        "plan", "--db", str(db_path), "--count", "1", "--output-dir", str(folder),
        "--song", "beach-vibe", "--no-refine", "--max-videos", "4",
    ])
    assert result.returncode == 0, result.stderr
    second = json.loads((folder / "mashup-01.json").read_text())
    expected = _expected(first)
    for pair, uses in _expected(second).items():
        expected[pair] = expected.get(pair, 0) + uses
    assert _counts(db_path) == expected


def test_variety_cuts_and_recap_shots_add_nothing(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    variety = _plan(db_path, tmp_path / "variety.json", ["--strategy", "variety", "--target-length", "6"])
    assert _expected(variety) == {}
    assert _counts(db_path) == {}
    song = _plan(db_path, tmp_path / "recap.json", ["--song", "beach-vibe", "--recap-length", "2"])
    assert any(shot.get("recap") is True for shot in song["shots"])
    assert _counts(db_path) == _expected(song)


def test_a_failed_count_save_leaves_the_mashup_row_unsaved(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE pair_uses (path_a TEXT NOT NULL, path_b TEXT NOT NULL, uses INTEGER NOT NULL, "
        "PRIMARY KEY (path_a, path_b))",
    )
    connection.execute(
        "CREATE TRIGGER fail_pair_uses BEFORE INSERT ON pair_uses "
        "BEGIN SELECT RAISE(ABORT, 'pair count failed'); END",
    )
    connection.commit()
    connection.close()
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(tmp_path / "song.json"),
        "--song", "beach-vibe", "--no-refine", "--max-videos", "4",
    ])
    assert result.returncode != 0
    assert _mashup_rows(db_path) == 0
    assert _counts(db_path) == {}


def test_pair_counts_survive_a_match_rebuild_and_a_forgotten_video(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    plan = _plan(db_path, tmp_path / "song.json", ["--song", "beach-vibe"])
    saved = _counts(db_path)
    assert saved == _expected(plan)
    rebuilt = run_cli(["matches", "--db", str(db_path)])
    assert rebuilt.returncode == 0, rebuilt.stderr
    forgotten = run_cli(["forget", "beach.mp4", "--db", str(db_path)])
    assert forgotten.returncode == 0, forgotten.stderr
    assert _counts(db_path) == saved
