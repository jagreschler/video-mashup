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


def test_groups_lists_counts_alphabetically_and_ungrouped(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _insert(db_path=db_path, path=str(tmp_path / "clip_a.mp4"), group="sunset")
    _insert(db_path=db_path, path=str(tmp_path / "clip_b.mp4"), group="beach")
    _insert(db_path=db_path, path=str(tmp_path / "clip_c.mp4"), group="beach")
    _insert(db_path=db_path, path=str(tmp_path / "clip_d.mp4"), group=None)
    result = run_cli(["groups", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line != ""]
    assert lines == ["beach: 2", "sunset: 1", "(ungrouped): 1"]


def test_groups_prints_empty_database_message(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    with FingerprintStore(path=str(db_path)):
        pass
    result = run_cli(["groups", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "No videos in database." in result.stdout
    connection = sqlite3.connect(db_path)
    count = connection.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
    connection.close()
    assert count == 0


def test_groups_name_lists_video_paths_alphabetically(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    later = str(tmp_path / "clip_b.mp4")
    earlier = str(tmp_path / "clip_a.mp4")
    other = str(tmp_path / "clip_c.mp4")
    _insert(db_path=db_path, path=later, group="beach")
    _insert(db_path=db_path, path=earlier, group="beach")
    _insert(db_path=db_path, path=other, group="ocean")
    result = run_cli(["groups", "beach", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    lines = [line for line in result.stdout.splitlines() if line != ""]
    assert lines == [earlier, later]


def test_groups_name_prints_missing_group_message(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _insert(db_path=db_path, path=str(tmp_path / "clip_a.mp4"), group="hike")
    result = run_cli(["groups", "sunset", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    assert "No videos in group: sunset" in result.stdout
