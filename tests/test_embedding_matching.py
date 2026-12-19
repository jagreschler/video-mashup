import json
import sqlite3
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _insert_video(*, connection, path: str, fingerprint: str, embedding, group=None) -> None:
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
        "VALUES (?, 10, 1, 10.0, 8.0, 2.0, ?)",
        (path, group),
    )
    cursor = connection.execute("SELECT id FROM videos WHERE path = ?", (path,))
    video_id = cursor.fetchone()[0]
    for time in (0.0, 2.5, 5.0):
        connection.execute(
            "INSERT INTO frames (video_id, time, fingerprint, embedding) VALUES (?, ?, ?, ?)",
            (video_id, time, fingerprint, embedding),
        )


def _library(folder: Path, *, embedded: bool) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    db_path = folder / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    high = None
    low = None
    if embedded is True:
        high = _blob([1.0, 0.0, 0.0, 0.0])
        low = _blob([0.0, 1.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        _insert_video(connection=connection, path=str(folder / "high-a.mp4"), fingerprint="0000000000000000", embedding=high)
        _insert_video(connection=connection, path=str(folder / "high-b.mp4"), fingerprint="ffffffffffffffff", embedding=high)
        _insert_video(connection=connection, path=str(folder / "low-a.mp4"), fingerprint="aaaaaaaaaaaaaaaa", embedding=low)
        _insert_video(connection=connection, path=str(folder / "low-b.mp4"), fingerprint="aaaaaaaaaaaaaaaa", embedding=high)
    return db_path


def test_candidates_use_embeddings_and_drop_low_cosine_pairs(tmp_path: Path) -> None:
    db_path = _library(tmp_path, embedded=True)
    report = tmp_path / "candidates.html"
    result = run_cli(["candidates", "--db", str(db_path), "--report", str(report), "--no-open"])
    assert result.returncode == 0, result.stderr
    text = result.stdout
    assert "high-a.mp4" in text and "high-b.mp4" in text
    assert "low-a.mp4 <-> low-b.mp4" not in text
    assert "low-b.mp4 <-> low-a.mp4" not in text
    assert text.find("high-a.mp4") < text.find("low-a.mp4") or "low-a.mp4" not in text
    strict = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open", "--min-similarity", "0.99"],
    )
    assert strict.returncode == 0, strict.stderr
    assert "high-a.mp4" in strict.stdout and "high-b.mp4" in strict.stdout
    assert "low-a.mp4" not in strict.stdout


def test_candidates_fall_back_to_dhash_without_embeddings_or_visual_score(tmp_path: Path) -> None:
    plain = _library(tmp_path / "plain", embedded=False)
    hashed = run_cli(["candidates", "--db", str(plain), "--report", str(tmp_path / "plain.html"), "--no-open"])
    assert hashed.returncode == 0, hashed.stderr
    assert "low-a.mp4" in hashed.stdout and "low-b.mp4" in hashed.stdout
    embedded = _library(tmp_path / "embedded", embedded=True)
    visual_off = run_cli(
        ["candidates", "--db", str(embedded), "--report", str(tmp_path / "off.html"), "--no-open", "--no-visual-score"],
    )
    assert visual_off.returncode == 0, visual_off.stderr
    assert "low-a.mp4" in visual_off.stdout and "low-b.mp4" in visual_off.stdout


def test_plan_uses_embeddings_and_respects_group_and_dates(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    high = _blob([1.0, 0.0, 0.0, 0.0])
    low = _blob([0.0, 1.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        _insert_video(connection=connection, path=str(tmp_path / "2024-01-01-beach-a.mp4"), fingerprint="0000000000000000", embedding=high, group="beach")
        _insert_video(connection=connection, path=str(tmp_path / "2024-02-02-beach-b.mp4"), fingerprint="ffffffffffffffff", embedding=high, group="beach")
        _insert_video(connection=connection, path=str(tmp_path / "2024-03-03-beach-c.mp4"), fingerprint="0000000000000000", embedding=low, group="beach")
        _insert_video(connection=connection, path=str(tmp_path / "2024-03-03-trip-a.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
    output = tmp_path / "mashup.json"
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--group", "beach", "--different-dates", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    names = [Path(shot["video_path"]).name for shot in plan["shots"]]
    joined = " ".join(names)
    assert "beach-a.mp4" in joined and "beach-b.mp4" in joined
    assert "beach-c.mp4" not in joined
    assert "trip-a.mp4" not in joined


def test_plan_falls_back_when_frames_have_no_embeddings(tmp_path: Path) -> None:
    db_path = _library(tmp_path, embedded=False)
    output = tmp_path / "mashup.json"
    result = run_cli(["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--no-refine"])
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    assert len(plan["shots"]) >= 1
