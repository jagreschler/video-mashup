import subprocess
from pathlib import Path

from video_builders import write_solid_video


def run_cli(arguments: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["video-mashup", *arguments],
        capture_output=True,
        text=True,
    )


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
