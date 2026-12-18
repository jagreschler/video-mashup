from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from db_helpers import video_rows


def test_prune_missing_database_exits_with_error(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    result = run_cli(["prune", "--db", str(missing)])
    assert result.returncode == 1
    assert str(missing) in result.stderr
    assert result.stdout == ""
    assert missing.exists() is False


def test_prune_missing_folder_exits_without_wiping(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "keep.mp4", kind="checker", frame_count=8, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    missing = tmp_path / "unmounted-drive"
    result = run_cli(["prune", str(missing), "--db", str(db_path)])
    assert result.returncode == 1
    assert str(missing) in result.stderr
    assert result.stdout == ""
    assert len(video_rows(db_path)) == 1
