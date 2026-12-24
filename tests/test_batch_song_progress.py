import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _insert(*, connection, path: str, embedding: bytes) -> None:
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
        "VALUES (?, 10, 1, 10.0, 8.0, 2.0, NULL)",
        (path,),
    )
    video_id = connection.execute("SELECT id FROM videos WHERE path = ?", (path,)).fetchone()[0]
    for time in (0.0, 2.0, 4.0, 6.0):
        connection.execute(
            "INSERT INTO frames (video_id, time, fingerprint, embedding) VALUES (?, ?, ?, ?)",
            (video_id, time, "0000000000000000", embedding),
        )


def test_batch_plan_prints_each_mashup_as_it_is_saved(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    assert "[1/2]" in result.stdout
    assert "[2/2]" in result.stdout
    assert result.stdout.count("Saved ") == 2
    assert result.stdout.count("mashup-01.json") == 1
    assert result.stdout.count("mashup-02.json") == 1
    assert "mash-ups saved" not in result.stdout


def test_song_batch_writes_song_plans_without_needing_pair_cuts(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    high = _blob([1.0, 0.0, 0.0, 0.0])
    paths = (
        str(tmp_path / "beach.mp4"),
        str(tmp_path / "sunset.mp4"),
        str(tmp_path / "hike.mp4"),
        str(tmp_path / "city.mp4"),
    )
    with store:
        connection = store.connection()
        for path in paths:
            _insert(connection=connection, path=path, embedding=high)
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="summer-breeze", source_path=paths[0], audio_path=None, duration_seconds=6.0,
            cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--song", "summer-breeze", "--max-videos", "2", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    assert "[1/2]" in result.stdout
    assert "[2/2]" in result.stdout
    first = json.loads((folder / "mashup-01.json").read_text())
    second = json.loads((folder / "mashup-02.json").read_text())
    assert first["song_name"] == "summer-breeze"
    assert second["song_name"] == "summer-breeze"
    assert len(first["shots"]) == 3
    assert len(second["shots"]) == 3


def _edit(*, plan: dict) -> tuple:
    edit = []
    for shot in plan["shots"]:
        edit.append((shot["video_path"], shot["in_seconds"]))
    return tuple(edit)


def test_song_batch_writes_the_requested_count_when_combinations_run_out(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=100, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    store = FingerprintStore(path=str(db_path))
    high = _blob([1.0, 0.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        rows = connection.execute("SELECT id FROM frames").fetchall()
        for row in rows:
            connection.execute("UPDATE frames SET embedding = ? WHERE id = ?", (high, row[0]))
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="beach-vibe", source_path=str(videos / "beach.mp4"), audio_path=None,
            duration_seconds=8.0, cuts=(2.0, 4.0, 6.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "3", "--output-dir", str(folder), "--song", "beach-vibe", "--no-refine", "--max-videos", "2"],
    )
    assert result.returncode == 0, result.stderr
    written = []
    for index in (1, 2, 3):
        path = folder / f"mashup-0{index}.json"
        assert path.is_file()
        written.append(json.loads(path.read_text()))
    assert len(written) == 3
    edits = []
    for plan in written:
        edits.append(_edit(plan=plan))
    distinct = set(edits)
    assert len(distinct) > 1


def test_batch_without_a_song_still_stops_when_combinations_run_out(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "4", "--output-dir", str(folder), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    written = list(folder.glob("mashup-*.json"))
    assert len(written) < 4
    assert len(written) > 0
