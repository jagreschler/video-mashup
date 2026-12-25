import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _library(*, root: Path) -> Path:
    folder = root / "beach"
    folder.mkdir()
    write_solid_video(path=folder / "2024-01-02-clip_a.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=folder / "2024-01-02-clip_b.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=folder / "2024-01-03-clip_c.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = root / "fingerprints.sqlite3"
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr
    store = FingerprintStore(path=str(db_path))
    embedding = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float16).tobytes()
    with store:
        connection = store.connection()
        connection.execute("UPDATE frames SET embedding = ?", (embedding,))
    saved = run_cli(["matches", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr
    return db_path


def _names(*, path: Path) -> list[str]:
    plan = json.loads(path.read_text())
    names = []
    for shot in plan["shots"]:
        names.append(Path(shot["video_path"]).name)
    return names


def test_saved_matches_and_different_dates_keep_same_date_videos_apart(tmp_path: Path) -> None:
    off_root = tmp_path / "off"
    on_root = tmp_path / "on"
    off_root.mkdir()
    on_root.mkdir()
    off_db = _library(root=off_root)
    on_db = _library(root=on_root)
    off = off_root / "mashup.json"
    on = on_root / "mashup.json"
    plain = run_cli([
        "plan", "--db", str(off_db), "--output", str(off), "--target-length", "6", "--no-refine",
    ])
    flagged = run_cli([
        "plan", "--db", str(on_db), "--output", str(on), "--target-length", "6",
        "--different-dates", "--no-refine",
    ])
    assert plain.returncode == 0, plain.stderr
    assert flagged.returncode == 0, flagged.stderr
    off_names = _names(path=off)
    on_names = _names(path=on)
    assert off_names[0] == "2024-01-02-clip_a.mp4" and off_names[1] == "2024-01-02-clip_b.mp4"
    index = 1
    while index < len(on_names):
        previous = on_names[index - 1]
        current = on_names[index]
        neighbors = previous == "2024-01-02-clip_a.mp4" and current == "2024-01-02-clip_b.mp4"
        swapped = previous == "2024-01-02-clip_b.mp4" and current == "2024-01-02-clip_a.mp4"
        assert neighbors is False and swapped is False
        index = index + 1
    assert "2024-01-03-clip_c.mp4" in on_names
