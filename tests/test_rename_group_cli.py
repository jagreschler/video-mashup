import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _insert(*, db_path: Path, path: str, group: str | None) -> None:
    with FingerprintStore(path=str(db_path)) as store:
        connection = store.connection()
        connection.execute(
            "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
            "VALUES (?, 1, 1, 10, 1, 2, ?)",
            (path, group),
        )


def _groups(db_path: Path) -> list[str | None]:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT video_group FROM videos ORDER BY path").fetchall()
    connection.close()
    return [row[0] for row in rows]


def test_rename_group_updates_matching_videos_and_can_merge(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _insert(db_path=db_path, path=str(tmp_path / "clip_a.mp4"), group="beach")
    _insert(db_path=db_path, path=str(tmp_path / "clip_b.mp4"), group="ocean")
    result = run_cli(["rename-group", "beach", "ocean", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "Renamed 1" in result.stdout
    assert _groups(db_path) == ["ocean", "ocean"]


def test_rename_group_is_idempotent_when_names_match_or_old_is_missing(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _insert(db_path=db_path, path=str(tmp_path / "clip_a.mp4"), group="hike")
    same = run_cli(["rename-group", "hike", "hike", "--db", str(db_path)])
    assert same.returncode == 0, same.stderr
    assert _groups(db_path) == ["hike"]
    missing = run_cli(["rename-group", "sunset", "beach", "--db", str(db_path)])
    assert missing.returncode == 0, missing.stderr
    assert "Renamed 0" in missing.stdout
    assert _groups(db_path) == ["hike"]


def test_rename_group_rejects_blank_names(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _insert(db_path=db_path, path=str(tmp_path / "clip_a.mp4"), group="beach")
    result = run_cli(["rename-group", "  ", "ocean", "--db", str(db_path)])
    assert result.returncode == 1
    assert result.stderr != ""
    assert _groups(db_path) == ["beach"]
