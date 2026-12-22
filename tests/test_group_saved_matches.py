import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _blob(values: list[float]) -> bytes:
    return np.array(values, dtype=np.float16).tobytes()


def _scan_group(*, folder: Path, db_path: Path, group: str) -> None:
    result = run_cli(["scan", str(folder), "--db", str(db_path), "--group", group])
    assert result.returncode == 0, result.stderr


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


def test_group_matches_rerun_keeps_other_group_saved_matches(tmp_path: Path) -> None:
    coast = tmp_path / "coast"
    trail = tmp_path / "trail"
    coast.mkdir()
    trail.mkdir()
    write_solid_video(path=coast / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=coast / "sunset.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=trail / "hike.mp4", kind="circle", frame_count=80, fps=10.0)
    write_solid_video(path=trail / "ocean.mp4", kind="circle", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan_group(folder=coast, db_path=db_path, group="coast")
    _scan_group(folder=trail, db_path=db_path, group="trail")
    _embed_names(db_path=db_path, names=("beach.mp4", "sunset.mp4"), vector=[1.0, 0.0, 0.0, 0.0])
    _embed_names(db_path=db_path, names=("hike.mp4", "ocean.mp4"), vector=[0.0, 1.0, 0.0, 0.0])
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    grouped = run_cli(["matches", "--db", str(db_path), "--group", "trail", "--min-similarity", "0.9"])
    assert grouped.returncode == 0, grouped.stderr
    _embed_names(db_path=db_path, names=("sunset.mp4",), vector=[0.0, 0.0, 1.0, 0.0])
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(tmp_path / "coast.json"), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--no-refine", "--group", "coast",
    ])
    assert result.returncode == 0, result.stderr
    plan = json.loads((tmp_path / "coast.json").read_text())
    names = []
    for shot in plan["shots"]:
        name = Path(shot["video_path"]).name
        if name not in names:
            names.append(name)
    assert "beach.mp4" in names
    assert "sunset.mp4" in names


def test_group_matches_rerun_keeps_cross_group_match(tmp_path: Path) -> None:
    coast = tmp_path / "coast"
    trail = tmp_path / "trail"
    coast.mkdir()
    trail.mkdir()
    write_solid_video(path=coast / "beach.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=trail / "hike.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    _scan_group(folder=coast, db_path=db_path, group="coast")
    _scan_group(folder=trail, db_path=db_path, group="trail")
    _embed_names(db_path=db_path, names=("beach.mp4", "hike.mp4"), vector=[1.0, 0.0, 0.0, 0.0])
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    grouped = run_cli(["matches", "--db", str(db_path), "--group", "trail"])
    assert grouped.returncode == 0, grouped.stderr
    _embed_names(db_path=db_path, names=("hike.mp4",), vector=[0.0, 1.0, 0.0, 0.0])
    result = run_cli([
        "plan", "--db", str(db_path), "--output", str(tmp_path / "cross.json"), "--target-length", "6",
        "--min-shot", "2", "--max-shot", "4", "--no-refine",
    ])
    assert result.returncode == 0, result.stderr
    plan = json.loads((tmp_path / "cross.json").read_text())
    names = []
    for shot in plan["shots"]:
        name = Path(shot["video_path"]).name
        if name not in names:
            names.append(name)
    assert "beach.mp4" in names
    assert "hike.mp4" in names
