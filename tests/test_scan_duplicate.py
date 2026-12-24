import shutil
from pathlib import Path

from db_helpers import dump_database
from scan_helpers import count_decodes
from scan_helpers import frames_for
from scan_helpers import group_for
from scan_helpers import run_cli
from scan_helpers import scan_videos
from video_builders import write_solid_video


def test_a_copy_in_another_folder_reuses_frames_and_decodes_once(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(beach / "clip.mp4", sunset / "clip.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = count_decodes(monkeypatch)
    scan_videos(folder=beach, db_path=db_path, group="beach")
    result = scan_videos(folder=sunset, db_path=db_path, group="sunset")
    assert calls["count"] == 1
    assert result.copied == 1
    assert frames_for(db_path=db_path, marker="beach") == frames_for(db_path=db_path, marker="sunset")
    assert group_for(db_path=db_path, marker="beach") == "beach"
    assert group_for(db_path=db_path, marker="sunset") == "sunset"


def test_a_renamed_copy_is_recognised(tmp_path: Path, monkeypatch) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = count_decodes(monkeypatch)
    scan_videos(folder=videos, db_path=db_path)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    result = scan_videos(folder=videos, db_path=db_path)
    assert calls["count"] == 1
    assert result.copied == 1
    assert frames_for(db_path=db_path, marker="beach.mp4") == frames_for(db_path=db_path, marker="sunset.mp4")


def test_scanning_the_same_folder_again_reports_cached(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    first = scan_videos(folder=videos, db_path=db_path)
    before = dump_database(db_path)
    second = run_cli(["scan", str(videos), "--db", str(db_path)])
    assert first.scanned == 1
    assert first.copied == 1
    assert "copied 0" in second.stdout
    assert dump_database(db_path) == before
