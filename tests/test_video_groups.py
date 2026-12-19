import json
import sqlite3
from pathlib import Path

from db_helpers import frame_rows
from scan_helpers import run_cli
from video_builders import write_solid_video


def _groups(db_path: Path) -> dict[str, str | None]:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT path, video_group FROM videos").fetchall()
    connection.close()
    found: dict[str, str | None] = {}
    for path, group in rows:
        found[Path(path).name] = group
    return found


def test_scan_group_tags_and_retags_cached_videos_without_resampling(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    first = run_cli(["scan", str(videos), "--db", str(db_path), "--group", "beach"])
    assert first.returncode == 0, first.stderr
    assert _groups(db_path)["clip.mp4"] == "beach"
    before = frame_rows(db_path)
    second = run_cli(["scan", str(videos), "--db", str(db_path), "--group", "trip"])
    assert second.returncode == 0, second.stderr
    assert "cached" in second.stdout
    assert "Scanned 0" in second.stdout
    assert _groups(db_path)["clip.mp4"] == "trip"
    assert frame_rows(db_path) == before
    third = run_cli(["scan", str(videos), "--db", str(db_path)])
    assert third.returncode == 0, third.stderr
    assert _groups(db_path)["clip.mp4"] == "trip"
    assert frame_rows(db_path) == before


def test_opening_old_database_adds_video_group_without_losing_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "old.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE videos (id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, "
        "file_size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, fps REAL NOT NULL, "
        "duration REAL NOT NULL, sample_fps REAL NOT NULL)",
    )
    connection.execute(
        "CREATE TABLE frames (id INTEGER PRIMARY KEY, video_id INTEGER NOT NULL, "
        "time REAL NOT NULL, fingerprint TEXT NOT NULL)",
    )
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps) "
        "VALUES ('/old/clip.mp4', 10, 1, 10.0, 1.0, 2.0)",
    )
    connection.execute(
        "INSERT INTO frames (video_id, time, fingerprint) VALUES (1, 0.0, '0000000000000000')",
    )
    connection.commit()
    connection.close()
    videos = tmp_path / "videos"
    videos.mkdir()
    result = run_cli(["scan", str(videos), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    connection = sqlite3.connect(db_path)
    columns = [row[1] for row in connection.execute("PRAGMA table_info(videos)").fetchall()]
    video_count = connection.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
    frame_count = connection.execute("SELECT COUNT(*) FROM frames").fetchone()[0]
    group = connection.execute("SELECT video_group FROM videos WHERE path = '/old/clip.mp4'").fetchone()[0]
    connection.close()
    assert "video_group" in columns
    assert video_count == 1
    assert frame_count == 1
    assert group is None


def _scan_two_groups(tmp_path: Path) -> Path:
    beach = tmp_path / "beach"
    trip = tmp_path / "trip"
    beach.mkdir()
    trip.mkdir()
    write_solid_video(path=beach / "beach-a.mp4", kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=beach / "beach-b.mp4", kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=trip / "trip-a.mp4", kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=trip / "trip-b.mp4", kind="checker", frame_count=40, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    beach_scan = run_cli(["scan", str(beach), "--db", str(db_path), "--group", "beach"])
    trip_scan = run_cli(["scan", str(trip), "--db", str(db_path), "--group", "trip"])
    assert beach_scan.returncode == 0, beach_scan.stderr
    assert trip_scan.returncode == 0, trip_scan.stderr
    return db_path


def test_candidates_group_excludes_other_groups(tmp_path: Path) -> None:
    db_path = _scan_two_groups(tmp_path)
    report = tmp_path / "candidates.html"
    result = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open", "--group", "beach"],
    )
    assert result.returncode == 0, result.stderr
    assert "beach-a.mp4" in result.stdout
    assert "beach-b.mp4" in result.stdout
    assert "trip-a.mp4" not in result.stdout
    assert "trip-b.mp4" not in result.stdout


def test_plan_group_excludes_other_groups(tmp_path: Path) -> None:
    db_path = _scan_two_groups(tmp_path)
    output = tmp_path / "mashup.json"
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--group", "trip"],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    paths = [shot["video_path"] for shot in plan["shots"]]
    assert len(paths) >= 1
    for path in paths:
        assert "trip-" in Path(path).name
        assert "beach-" not in Path(path).name


def test_empty_group_is_rejected(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    db_path = tmp_path / "fingerprints.sqlite3"
    scan = run_cli(["scan", str(videos), "--db", str(db_path), "--group", ""])
    candidates = run_cli(["candidates", "--db", str(db_path), "--group", "   "])
    plan = run_cli(["plan", "--db", str(db_path), "--group", ""])
    assert scan.returncode == 1
    assert candidates.returncode == 1
    assert plan.returncode == 1
    assert "group" in scan.stderr
    assert "group" in candidates.stderr
    assert "group" in plan.stderr
