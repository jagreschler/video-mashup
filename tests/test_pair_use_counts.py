import sqlite3
from pathlib import Path

import pytest

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.commands.record_mashup import RecordMashup
from video_mashup.repositories.pair_use_counts import PairUseCounts
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.mashup_plan import MashupPlan
from video_mashup.value_objects.mashup_shot import MashupShot
from video_mashup.value_objects.shot_transition import ShotTransition
from video_mashup.value_objects.song_cuts import SongCuts

BEACH, SUNSET, HIKE = "/videos/beach.mp4", "/videos/sunset.mp4", "/videos/hike.mp4"


def _shot(*, index: int, path: str, kind: str | None, recap: bool = False) -> MashupShot:
    transition = None
    if kind is not None:
        transition = ShotTransition(type=kind, distance=0, from_seconds=2.0, to_seconds=0.0)
    return MashupShot(index=index, video_path=path, in_seconds=0.0, out_seconds=2.0, duration_seconds=2.0, transition_out=transition, recap=recap)


def _save(*, db_path: Path, shots: tuple[MashupShot, ...], name: str) -> None:
    plan = MashupPlan(target_length_seconds=6.0, min_shot_seconds=2.0, max_shot_seconds=2.0, max_distance=10, total_duration_seconds=8.0, shots=shots, output_path=str(db_path.parent / name))
    recorder = RecordMashup()
    recorder.call(db_path=str(db_path), plan=plan)


def _counts(db_path: Path) -> dict:
    reader = PairUseCounts(path=str(db_path))
    return reader.load()


def _library(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "ocean.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    library = SongLibrary(path=str(db_path))
    library.save(song=SongCuts(name="beach-vibe", source_path=str(videos / "beach.mp4"), audio_path=None, duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00"))
    return db_path


def _song_plan(db_path: Path, output: Path) -> None:
    result = run_cli(["plan", "--db", str(db_path), "--output", str(output), "--song", "beach-vibe", "--no-refine", "--max-videos", "4"])
    assert result.returncode == 0, result.stderr


def test_a_pair_meeting_twice_in_either_order_adds_two(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    shots = (_shot(index=1, path=BEACH, kind="match"), _shot(index=2, path=SUNSET, kind="match"), _shot(index=3, path=BEACH, kind="match"), _shot(index=4, path=HIKE, kind=None))
    _save(db_path=db_path, shots=shots, name="song.json")
    counts = _counts(db_path)
    assert counts[(BEACH, SUNSET)] == 2
    assert counts[(BEACH, HIKE)] == 1


def test_saving_the_same_plan_again_adds_the_counts_again(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    shots = (_shot(index=1, path=BEACH, kind="match"), _shot(index=2, path=SUNSET, kind="match"), _shot(index=3, path=BEACH, kind="match"), _shot(index=4, path=HIKE, kind=None))
    _save(db_path=db_path, shots=shots, name="first.json")
    _save(db_path=db_path, shots=shots, name="second.json")
    counts = _counts(db_path)
    assert counts[(BEACH, SUNSET)] == 4
    assert counts[(BEACH, HIKE)] == 2


def test_variety_cuts_and_recap_shots_add_nothing(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    shots = (_shot(index=1, path=BEACH, kind="match"), _shot(index=2, path=SUNSET, kind="variety"), _shot(index=3, path=HIKE, kind="match"), _shot(index=4, path=BEACH, kind="match", recap=True), _shot(index=5, path=SUNSET, kind=None, recap=True))
    _save(db_path=db_path, shots=shots, name="recap.json")
    assert _counts(db_path) == {(BEACH, SUNSET): 1}


def test_a_failed_count_save_leaves_the_mashup_row_unsaved(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.execute("CREATE TABLE pair_uses (path_a TEXT NOT NULL, path_b TEXT NOT NULL, uses INTEGER NOT NULL, PRIMARY KEY (path_a, path_b))")
    connection.execute("CREATE TRIGGER fail_pair_uses BEFORE INSERT ON pair_uses BEGIN SELECT RAISE(ABORT, 'pair count failed'); END")
    connection.commit()
    connection.close()
    shots = (_shot(index=1, path=BEACH, kind="match"), _shot(index=2, path=SUNSET, kind=None))
    with pytest.raises(sqlite3.IntegrityError):
        _save(db_path=db_path, shots=shots, name="song.json")
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT COUNT(*) FROM mashups").fetchone()
    connection.close()
    assert rows[0] == 0
    assert _counts(db_path) == {}


def test_a_plan_and_a_song_batch_both_add_to_the_counts(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    _song_plan(db_path, tmp_path / "song.json")
    batch = run_cli(["plan", "--db", str(db_path), "--count", "1", "--output-dir", str(tmp_path / "batch"), "--song", "beach-vibe", "--no-refine", "--max-videos", "4"])
    assert batch.returncode == 0, batch.stderr
    total = 0
    for uses in _counts(db_path).values():
        total = total + uses
    assert total == 4


def test_pair_counts_survive_a_match_rebuild_and_a_forgotten_video(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    _song_plan(db_path, tmp_path / "song.json")
    saved = _counts(db_path)
    rebuilt = run_cli(["matches", "--db", str(db_path)])
    assert rebuilt.returncode == 0, rebuilt.stderr
    forgotten = run_cli(["forget", "beach.mp4", "--db", str(db_path)])
    assert forgotten.returncode == 0, forgotten.stderr
    assert _counts(db_path) == saved
