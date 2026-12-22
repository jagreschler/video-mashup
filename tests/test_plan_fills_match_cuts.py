import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _blob(values: list[float]) -> bytes:
    return np.array(values, dtype=np.float16).tobytes()


def _embed_names(*, db_path: Path, names: tuple[str, ...], vector: list[float]) -> None:
    store = FingerprintStore(path=str(db_path))
    embedding = _blob(vector)
    with store:
        connection = store.connection()
        rows = connection.execute(
            "SELECT frames.id, videos.path FROM frames JOIN videos ON videos.id = frames.video_id",
        ).fetchall()
        for frame_id, path in rows:
            name = Path(path).name
            if name in names:
                connection.execute("UPDATE frames SET embedding = ? WHERE id = ?", (embedding, frame_id))


def _plan(*, db_path: Path, output: Path, extra: list[str] | None = None):
    command = [
        "plan", "--db", str(db_path), "--output", str(output), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--no-refine",
    ]
    if extra is not None:
        command.extend(extra)
    result = run_cli(command)
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    names = []
    for shot in plan["shots"]:
        name = Path(shot["video_path"]).name
        if name not in names:
            names.append(name)
    return result, names


def test_plan_prints_progress_while_filling_missing_matches(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    _embed_names(db_path=db_path, names=("beach.mp4", "sunset.mp4"), vector=[1.0, 0.0, 0.0, 0.0])
    result, names = _plan(db_path=db_path, output=tmp_path / "filled.json")
    assert "[1/" in result.stdout
    assert "beach.mp4" in names
    reused, _again = _plan(db_path=db_path, output=tmp_path / "reused.json")
    assert "[1/" not in reused.stdout


def test_plan_refreshes_mixed_settings_and_keeps_other_group_matches(tmp_path: Path) -> None:
    coast = tmp_path / "coast"
    trail = tmp_path / "trail"
    coast.mkdir()
    trail.mkdir()
    write_solid_video(path=coast / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=coast / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=trail / "hike.mp4", kind="circle", frame_count=80, fps=10.0)
    write_solid_video(path=trail / "ocean.mp4", kind="circle", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    coast_scan = run_cli(["scan", str(coast), "--db", str(db_path), "--group", "coast"])
    assert coast_scan.returncode == 0, coast_scan.stderr
    trail_scan = run_cli(["scan", str(trail), "--db", str(db_path), "--group", "trail"])
    assert trail_scan.returncode == 0, trail_scan.stderr
    _embed_names(db_path=db_path, names=("beach.mp4", "sunset.mp4"), vector=[1.0, 0.0, 0.0, 0.0])
    _embed_names(db_path=db_path, names=("hike.mp4", "ocean.mp4"), vector=[0.0, 1.0, 0.0, 0.0])
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    grouped = run_cli(["matches", "--db", str(db_path), "--group", "trail", "--min-similarity", "0.9"])
    assert grouped.returncode == 0, grouped.stderr
    filled, _names = _plan(db_path=db_path, output=tmp_path / "mixed.json")
    assert "[1/" in filled.stdout
    _embed_names(db_path=db_path, names=("sunset.mp4",), vector=[0.0, 0.0, 1.0, 0.0])
    _embed_names(db_path=db_path, names=("ocean.mp4",), vector=[0.0, 0.0, 1.0, 0.0])
    _coast_a, coast_a = _plan(db_path=db_path, output=tmp_path / "coast-a.json", extra=["--group", "coast"])
    _coast_b, coast_b = _plan(db_path=db_path, output=tmp_path / "coast-b.json", extra=["--group", "coast"])
    coast_names = coast_a + coast_b
    assert "beach.mp4" in coast_names
    assert "sunset.mp4" in coast_names
    _trail_a, trail_a = _plan(db_path=db_path, output=tmp_path / "trail-a.json", extra=["--group", "trail"])
    _trail_b, trail_b = _plan(db_path=db_path, output=tmp_path / "trail-b.json", extra=["--group", "trail"])
    trail_names = trail_a + trail_b
    assert "hike.mp4" in trail_names
    assert "ocean.mp4" in trail_names


def test_batch_plan_saves_missing_matches_for_a_later_plan(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "hike.mp4", kind="circle", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    _embed_names(db_path=db_path, names=("beach.mp4", "sunset.mp4"), vector=[1.0, 0.0, 0.0, 0.0])
    _embed_names(db_path=db_path, names=("hike.mp4",), vector=[0.0, 1.0, 0.0, 0.0])
    folder = tmp_path / "batch"
    first = run_cli([
        "plan", "--db", str(db_path), "--count", "1", "--output-dir", str(folder), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--no-refine",
    ])
    assert first.returncode == 0, first.stderr
    _embed_names(db_path=db_path, names=("beach.mp4", "hike.mp4"), vector=[1.0, 0.0, 0.0, 0.0])
    _embed_names(db_path=db_path, names=("sunset.mp4",), vector=[0.0, 0.0, 1.0, 0.0])
    _result, names = _plan(db_path=db_path, output=tmp_path / "later.json")
    assert "sunset.mp4" in names
    assert "hike.mp4" not in names
