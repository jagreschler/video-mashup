import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.refined_cut_cache import RefinedCutCache
from video_mashup.value_objects.refined_cut import RefinedCut


def _seed(*, db_path: Path, path: Path, group: str | None) -> str:
    resolved = str(path.resolve())
    path.write_bytes(b"video")
    with FingerprintStore(path=str(db_path)) as store:
        connection = store.connection()
        connection.execute(
            "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
            "VALUES (?, 1, 1, 10, 1, 2, ?)",
            (resolved, group),
        )
        video_id = connection.execute("SELECT id FROM videos WHERE path = ?", (resolved,)).fetchone()[0]
        connection.execute(
            "INSERT INTO frames (video_id, time, fingerprint) VALUES (?, 0, 'hash')",
            (video_id,),
        )
    return resolved


def _counts(db_path: Path) -> tuple[int, int, int]:
    cache = RefinedCutCache(path=str(db_path))
    cache.load_all()
    connection = sqlite3.connect(db_path)
    videos = connection.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
    frames = connection.execute("SELECT COUNT(*) FROM frames").fetchone()[0]
    cuts = connection.execute("SELECT COUNT(*) FROM refined_cuts").fetchone()[0]
    connection.close()
    return videos, frames, cuts


def test_forget_removes_rows_and_keeps_video_files(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    kept = tmp_path / "beach2"
    kept.mkdir()
    forgotten = folder / "clip_a.mp4"
    neighbor = kept / "clip_b.mp4"
    path_a = _seed(db_path=db_path, path=forgotten, group="beach")
    path_b = _seed(db_path=db_path, path=neighbor, group="ocean")
    cache = RefinedCutCache(path=str(db_path))
    cache.save(cut=RefinedCut(
        path_a=path_a, path_b=path_b, coarse_out=1.0, coarse_in=1.0,
        refined_out=1.0, refined_in=1.0, similarity=0.9,
    ))
    result = run_cli(["forget", str(folder), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "Removed 1" in result.stdout
    assert forgotten.is_file() is True
    assert neighbor.is_file() is True
    assert _counts(db_path) == (1, 1, 0)
    again = run_cli(["forget", str(folder) + "/", "--db", str(db_path)])
    assert again.returncode == 0, again.stderr
    assert "Removed 0" in again.stdout


def test_forget_group_and_path_intersection_and_missing_args(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "hike"
    folder.mkdir()
    beach = folder / "clip_a.mp4"
    ocean = folder / "clip_b.mp4"
    _seed(db_path=db_path, path=beach, group="beach")
    _seed(db_path=db_path, path=ocean, group="ocean")
    missing = run_cli(["forget", "--db", str(db_path)])
    assert missing.returncode == 1
    assert missing.stderr != ""
    assert _counts(db_path)[0] == 2
    result = run_cli(["forget", str(folder), "--group", "beach", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert beach.is_file() is True
    assert ocean.is_file() is True
    connection = sqlite3.connect(db_path)
    groups = [row[0] for row in connection.execute("SELECT video_group FROM videos").fetchall()]
    connection.close()
    assert groups == ["ocean"]
    grouped = run_cli(["forget", "--group", "ocean", "--db", str(db_path)])
    assert grouped.returncode == 0, grouped.stderr
    assert _counts(db_path) == (0, 0, 0)
    assert ocean.is_file() is True


def test_forget_matches_stored_path_after_file_is_moved(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    clip = tmp_path / "clip_a.mp4"
    stored = _seed(db_path=db_path, path=clip, group="beach")
    clip.unlink()
    result = run_cli(["forget", stored, "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "Removed 1" in result.stdout
    assert _counts(db_path) == (0, 0, 0)
