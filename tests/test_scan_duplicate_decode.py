import os
import shutil
from pathlib import Path

from scan_helpers import count_decodes
from scan_helpers import frames_for
from scan_helpers import scan_videos
from video_builders import write_solid_video


def test_same_size_different_contents_are_both_decoded(tmp_path: Path, monkeypatch) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    beach = videos / "beach.mp4"
    sunset = videos / "sunset.mp4"
    write_solid_video(path=beach, kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=sunset, kind="stripes", frame_count=12, fps=10.0)
    if beach.stat().st_size < sunset.stat().st_size:
        beach.write_bytes(beach.read_bytes() + b"\0" * (sunset.stat().st_size - beach.stat().st_size))
    if sunset.stat().st_size < beach.stat().st_size:
        sunset.write_bytes(sunset.read_bytes() + b"\0" * (beach.stat().st_size - sunset.stat().st_size))
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = count_decodes(monkeypatch)
    result = scan_videos(folder=videos, db_path=db_path)
    assert calls["count"] == 2
    assert result.copied == 0
    assert frames_for(db_path=db_path, marker="beach.mp4") != frames_for(db_path=db_path, marker="sunset.mp4")


def test_a_missing_stored_copy_is_not_used(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    source = beach / "clip.mp4"
    write_solid_video(path=source, kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = count_decodes(monkeypatch)
    scan_videos(folder=beach, db_path=db_path)
    shutil.copyfile(source, sunset / "clip.mp4")
    source.unlink()
    missing = scan_videos(folder=sunset, db_path=db_path)
    assert missing.copied == 0
    assert calls["count"] == 2


def test_a_changed_stored_copy_is_not_used(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    hike = tmp_path / "hike"
    beach.mkdir()
    hike.mkdir()
    source = beach / "clip.mp4"
    write_solid_video(path=source, kind="checker", frame_count=12, fps=10.0)
    original = source.read_bytes()
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = count_decodes(monkeypatch)
    scan_videos(folder=beach, db_path=db_path)
    write_solid_video(path=source, kind="circle", frame_count=16, fps=10.0)
    os.utime(source, ns=(source.stat().st_atime_ns, source.stat().st_mtime_ns + 1_000_000))
    (hike / "clip.mp4").write_bytes(original)
    changed = scan_videos(folder=hike, db_path=db_path)
    assert changed.copied == 0
    assert calls["count"] == 2


def test_a_different_sample_rate_is_decoded_again(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="stripes", frame_count=20, fps=10.0)
    shutil.copyfile(beach / "clip.mp4", sunset / "clip.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = count_decodes(monkeypatch)
    scan_videos(folder=beach, db_path=db_path, sample_fps=2.0)
    result = scan_videos(folder=sunset, db_path=db_path, sample_fps=4.0)
    assert calls["count"] == 2
    assert result.copied == 0
