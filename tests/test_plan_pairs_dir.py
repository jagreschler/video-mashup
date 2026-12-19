import json
from pathlib import Path

import numpy as np

from scan_helpers import run_cli
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _blob(values: list[float]) -> bytes:
    array = np.array(values, dtype=np.float16)
    return array.tobytes()


def _insert(*, connection, path: str, fingerprint: str, embedding=None, group=None) -> None:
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


def _library(folder: Path, *, embedded: bool, collide: bool = False) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    db_path = folder / "fingerprints.sqlite3"
    store = FingerprintStore(path=str(db_path))
    high = None
    if embedded is True:
        high = _blob([1.0, 0.0, 0.0, 0.0])
    with store:
        connection = store.connection()
        if collide is True:
            _insert(connection=connection, path=str(folder / "a" / "sunset.mp4"), fingerprint="0000000000000000", embedding=high)
            _insert(connection=connection, path=str(folder / "b" / "sunset.mp4"), fingerprint="0000000000000000", embedding=high)
            _insert(connection=connection, path=str(folder / "c" / "sunset.mp4"), fingerprint="0000000000000000", embedding=high)
            return db_path
        _insert(connection=connection, path=str(folder / "sunset-a.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "sunset-b.mp4"), fingerprint="0000000000000000", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "beach-a.mp4"), fingerprint="ffffffffffffffff", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "beach-b.mp4"), fingerprint="ffffffffffffffff", embedding=high, group="trip")
        _insert(connection=connection, path=str(folder / "hike-a.mp4"), fingerprint="aaaaaaaaaaaaaaaa", embedding=high, group="other")
    return db_path


def test_plan_without_pairs_dir_still_writes_one_output(tmp_path: Path) -> None:
    db_path = _library(tmp_path, embedded=False)
    output = tmp_path / "mashup.json"
    result = run_cli(["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--no-refine"])
    assert result.returncode == 0, result.stderr
    assert output.is_file()
    assert "Saved" in result.stdout


def test_plan_pairs_dir_writes_ranked_pair_files(tmp_path: Path) -> None:
    db_path = _library(tmp_path / "lib", embedded=False)
    pairs_dir = tmp_path / "pairs"
    result = run_cli(
        ["plan", "--db", str(db_path), "--pairs-dir", str(pairs_dir), "--target-length", "6", "--no-refine", "--name", "sunset"],
    )
    assert result.returncode == 0, result.stderr
    written = pairs_dir / "sunset-a__sunset-b.json"
    assert written.is_file()
    plan = json.loads(written.read_text())
    names = [Path(shot["video_path"]).name for shot in plan["shots"]]
    joined = " ".join(names)
    assert "sunset-a.mp4" in joined and "sunset-b.mp4" in joined
    assert "beach-a.mp4" not in joined
    assert "1 pair" in result.stdout or "1 pair plan" in result.stdout
    assert str(pairs_dir) in result.stdout
    again = run_cli(
        ["plan", "--db", str(db_path), "--pairs-dir", str(pairs_dir), "--target-length", "6", "--no-refine", "--name", "sunset"],
    )
    assert again.returncode == 0, again.stderr
    assert written.is_file()


def test_plan_pairs_dir_honors_top_pairs_embeddings_and_empty_matches(tmp_path: Path) -> None:
    hashed = _library(tmp_path / "hash", embedded=False)
    limited = tmp_path / "limited"
    top = run_cli(
        ["plan", "--db", str(hashed), "--pairs-dir", str(limited), "--target-length", "6", "--no-refine", "--top-pairs", "1", "--group", "trip"],
    )
    assert top.returncode == 0, top.stderr
    files = list(limited.glob("*.json"))
    assert len(files) == 1
    embedded = _library(tmp_path / "embed", embedded=True)
    embed_dir = tmp_path / "embed-pairs"
    visual = run_cli(
        ["plan", "--db", str(embedded), "--pairs-dir", str(embed_dir), "--target-length", "6", "--same-name"],
    )
    assert visual.returncode == 0, visual.stderr
    assert (embed_dir / "sunset-a__sunset-b.json").is_file()
    empty_dir = tmp_path / "empty"
    empty = run_cli(
        ["plan", "--db", str(hashed), "--pairs-dir", str(empty_dir), "--target-length", "6", "--no-refine", "beach-a.mp4", "hike-a.mp4"],
    )
    assert empty.returncode == 0, empty.stderr
    assert "No pair plans written." in empty.stdout
    assert list(empty_dir.glob("*.json")) == []
    bad = run_cli(["plan", "--db", str(hashed), "--pairs-dir", str(tmp_path / "bad"), "--top-pairs", "0"])
    assert bad.returncode == 1
    assert "top-pairs" in bad.stderr


def test_plan_pairs_dir_renames_duplicate_stems(tmp_path: Path) -> None:
    db_path = _library(tmp_path / "collide", embedded=False, collide=True)
    pairs_dir = tmp_path / "collide-pairs"
    result = run_cli(
        ["plan", "--db", str(db_path), "--pairs-dir", str(pairs_dir), "--target-length", "6", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    names = sorted(path.name for path in pairs_dir.glob("*.json"))
    assert "sunset__sunset.json" in names
    assert "sunset__sunset-2.json" in names
    assert "sunset__sunset-3.json" in names
