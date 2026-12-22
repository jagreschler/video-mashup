import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _blob(values: list[float]) -> bytes:
    return np.array(values, dtype=np.float16).tobytes()


def _library(tmp_path: Path) -> tuple[Path, Path]:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "hike.mp4", kind="circle", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return videos, db_path


def _embed(*, db_path: Path, aligned: str, other: str) -> None:
    store = FingerprintStore(path=str(db_path))
    same = _blob([1.0, 0.0, 0.0, 0.0])
    apart = _blob([0.0, 1.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        rows = connection.execute(
            "SELECT frames.id, videos.path FROM frames JOIN videos ON videos.id = frames.video_id",
        ).fetchall()
        for frame_id, path in rows:
            embedding = apart
            if path.endswith(aligned) or path.endswith(other):
                embedding = same
            connection.execute("UPDATE frames SET embedding = ? WHERE id = ?", (embedding, frame_id))


def _plan_names(*, db_path: Path, output: Path) -> list[str]:
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(output), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    names = []
    for shot in plan["shots"]:
        name = Path(shot["video_path"]).name
        if name not in names:
            names.append(name)
    return names


def test_plan_without_saved_matches_still_writes_a_mashup(tmp_path: Path) -> None:
    _videos, db_path = _library(tmp_path)
    _embed(db_path=db_path, aligned="beach.mp4", other="sunset.mp4")
    names = _plan_names(db_path=db_path, output=tmp_path / "plain.json")
    assert "beach.mp4" in names
    assert "sunset.mp4" in names


def test_plan_saves_missing_matches_for_a_later_plan(tmp_path: Path) -> None:
    _videos, db_path = _library(tmp_path)
    _embed(db_path=db_path, aligned="beach.mp4", other="sunset.mp4")
    first = _plan_names(db_path=db_path, output=tmp_path / "first.json")
    assert "sunset.mp4" in first
    _embed(db_path=db_path, aligned="beach.mp4", other="hike.mp4")
    names = _plan_names(db_path=db_path, output=tmp_path / "second.json")
    assert "sunset.mp4" in names
    assert "hike.mp4" not in names


def test_plan_reuses_saved_matches_after_embeddings_change(tmp_path: Path) -> None:
    _videos, db_path = _library(tmp_path)
    _embed(db_path=db_path, aligned="beach.mp4", other="sunset.mp4")
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    _embed(db_path=db_path, aligned="beach.mp4", other="hike.mp4")
    names = _plan_names(db_path=db_path, output=tmp_path / "saved.json")
    assert "sunset.mp4" in names
    assert "hike.mp4" not in names


def test_matches_rerun_rebuilds_after_a_video_is_forgotten(tmp_path: Path) -> None:
    videos, db_path = _library(tmp_path)
    _embed(db_path=db_path, aligned="beach.mp4", other="sunset.mp4")
    first = run_cli(["matches", "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    forgotten = run_cli(["forget", str(videos / "hike.mp4"), "--db", str(db_path)])
    assert forgotten.returncode == 0, forgotten.stderr
    again = run_cli(["matches", "--db", str(db_path)])
    assert again.returncode == 0, again.stderr
    names = _plan_names(db_path=db_path, output=tmp_path / "rebuilt.json")
    assert "hike.mp4" not in names
    assert "beach.mp4" in names
    assert "sunset.mp4" in names


def test_plan_falls_back_when_a_saved_video_was_rescanned(tmp_path: Path) -> None:
    videos, db_path = _library(tmp_path)
    _embed(db_path=db_path, aligned="beach.mp4", other="sunset.mp4")
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    write_solid_video(path=videos / "beach.mp4", kind="stripes", frame_count=80, fps=10.0)
    scan_folder(folder=videos, db_path=db_path)
    _embed(db_path=db_path, aligned="beach.mp4", other="hike.mp4")
    names = _plan_names(db_path=db_path, output=tmp_path / "rescanned.json")
    assert "hike.mp4" in names
    assert "sunset.mp4" not in names
    _embed(db_path=db_path, aligned="beach.mp4", other="sunset.mp4")
    again = _plan_names(db_path=db_path, output=tmp_path / "rescanned-again.json")
    assert "hike.mp4" in again
    assert "sunset.mp4" not in again
