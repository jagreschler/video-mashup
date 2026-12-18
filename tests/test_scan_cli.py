import os
import subprocess
from importlib.metadata import version
from pathlib import Path

from db_helpers import frame_rows
from db_helpers import table_names
from db_helpers import video_rows
from video_builders import write_solid_video


def run_cli(
    arguments: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess:
    merged = os.environ.copy()
    if env is not None:
        merged.update(env)
    return subprocess.run(
        ["video-mashup", *arguments],
        cwd=cwd,
        env=merged,
        capture_output=True,
        text=True,
    )


def test_version_and_help() -> None:
    version_result = run_cli(["--version"])
    help_result = run_cli(["--help"])
    scan_help = run_cli(["scan", "--help"])
    assert version_result.returncode == 0
    assert version("video-mashup") in version_result.stdout
    assert help_result.returncode == 0
    assert "scan" in help_result.stdout
    assert scan_help.returncode == 0
    assert "--db" in scan_help.stdout
    assert "--output" not in scan_help.stdout


def test_scan_stores_videos_and_frames(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    clip = videos / "one.mp4"
    write_solid_video(path=clip, kind="checker", frame_count=20, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"

    result = run_cli(["scan", str(videos), "--fps", "2", "--db", str(db_path)])

    assert result.returncode == 0
    assert db_path.is_file()
    names = table_names(db_path)
    assert "videos" in names
    assert "frames" in names
    stored_videos = video_rows(db_path)
    stored_frames = frame_rows(db_path)
    assert len(stored_videos) == 1
    video = stored_videos[0]
    assert video["path"] == str(clip.resolve())
    assert video["file_size"] == clip.stat().st_size
    assert video["mtime_ns"] == clip.stat().st_mtime_ns
    assert video["fps"] == 10.0
    assert video["duration"] > 0
    assert video["sample_fps"] == 2.0
    assert len(stored_frames) >= 1
    first = stored_frames[0]
    assert first["video_id"] == video["id"]
    assert isinstance(first["time"], float)
    assert len(first["fingerprint"]) == 16
    summary = result.stdout.strip()
    assert "1 video" in summary or "1 videos" in summary
    assert "cached" in summary
    assert "frame" in summary
    assert str(db_path) in summary


def test_scan_respects_sample_fps(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="circle", frame_count=20, fps=10.0)
    slow_db = tmp_path / "slow.sqlite3"
    fast_db = tmp_path / "fast.sqlite3"

    slow = run_cli(["scan", str(videos), "--fps", "1", "--db", str(slow_db)])
    fast = run_cli(["scan", str(videos), "--fps", "4", "--db", str(fast_db)])

    assert slow.returncode == 0
    assert fast.returncode == 0
    slow_frames = frame_rows(slow_db)
    fast_frames = frame_rows(fast_db)
    assert len(fast_frames) > len(slow_frames)
    slow_times = [frame["time"] for frame in slow_frames]
    fast_times = [frame["time"] for frame in fast_frames]
    assert slow_times == sorted(slow_times)
    assert fast_times == sorted(fast_times)
    if len(slow_times) >= 2:
        slow_gap = slow_times[1] - slow_times[0]
        assert 0.8 <= slow_gap <= 1.2
    if len(fast_times) >= 2:
        fast_gap = fast_times[1] - fast_times[0]
        assert 0.15 <= fast_gap <= 0.4


def test_scan_skips_non_video_and_empty_files(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    nested = videos / "nested"
    nested.mkdir(parents=True)
    keep = videos / "keep.mp4"
    also = nested / "also.WEBM"
    write_solid_video(path=keep, kind="checker", frame_count=10)
    write_solid_video(path=also, kind="circle", frame_count=10)
    (videos / "skip.txt").write_text("hello")
    (videos / "blank.avi").write_bytes(b"")
    db_path = tmp_path / "fingerprints.sqlite3"

    result = run_cli(["scan", str(videos), "--db", str(db_path)])

    assert result.returncode == 0
    paths = [row["path"] for row in video_rows(db_path)]
    assert paths == [str(keep.resolve()), str(also.resolve())]


def test_scan_defaults_use_home_database(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=20, fps=10.0)
    home = tmp_path / "home"
    home.mkdir()

    result = run_cli(["scan", str(videos)], env={"HOME": str(home)})

    db_path = home / ".video-mashup" / "fingerprints.sqlite3"
    assert result.returncode == 0
    assert db_path.is_file()
    stored = video_rows(db_path)
    assert stored[0]["sample_fps"] == 2.0
    assert stored[0]["path"] == str((videos / "clip.mp4").resolve())
    assert str(db_path) in result.stdout


def test_scan_missing_folder_exits_with_error(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    db_path = tmp_path / "fingerprints.sqlite3"
    result = run_cli(["scan", str(missing), "--db", str(db_path)])
    assert result.returncode == 1
    assert str(missing) in result.stderr
    assert result.stdout == ""
    assert db_path.exists() is False


def test_scan_invalid_fps_exits_with_error(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=4)
    db_path = tmp_path / "fingerprints.sqlite3"

    zero = run_cli(["scan", str(videos), "--fps", "0", "--db", str(db_path)])
    negative = run_cli(["scan", str(videos), "--fps", "-1", "--db", str(db_path)])

    assert zero.returncode == 1
    assert negative.returncode == 1
    assert "fps" in zero.stderr.lower()
    assert "fps" in negative.stderr.lower()
