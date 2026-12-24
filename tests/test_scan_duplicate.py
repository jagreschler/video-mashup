import os
import shutil
import sqlite3
from pathlib import Path

from db_helpers import dump_database
from db_helpers import frame_rows
from db_helpers import video_rows
from scan_helpers import run_cli
from video_builders import write_solid_video
from video_mashup.commands.sample_video_frames import SampleVideoFrames
from video_mashup.commands.scan_videos import ScanVideos


def _scan(*, folder: Path, db_path: Path, sample_fps: float = 2.0, group: str | None = None):
    scanner = ScanVideos()
    return scanner.call(folder=str(folder), sample_fps=sample_fps, db_path=str(db_path), group=group)

def _count_decodes(monkeypatch) -> dict:
    calls = {"count": 0}
    real_call = SampleVideoFrames.call

    def counting(self, **kwargs):
        calls["count"] = calls["count"] + 1
        return real_call(self, **kwargs)

    monkeypatch.setattr(SampleVideoFrames, "call", counting)
    return calls

def _frames_for(*, db_path: Path, marker: str) -> tuple:
    paths = {row["id"]: row["path"] for row in video_rows(db_path)}
    frames = []
    for row in frame_rows(db_path):
        if marker in paths[row["video_id"]]:
            frames.append((row["time"], row["fingerprint"]))
    return tuple(frames)

def _group_for(*, db_path: Path, marker: str) -> str | None:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT path, video_group FROM videos").fetchall()
    connection.close()
    for path, group in rows:
        if marker in path:
            return group
    return None

def test_a_copy_in_another_folder_reuses_frames_and_decodes_once(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(beach / "clip.mp4", sunset / "clip.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = _count_decodes(monkeypatch)
    _scan(folder=beach, db_path=db_path, group="beach")
    result = _scan(folder=sunset, db_path=db_path, group="sunset")
    assert calls["count"] == 1
    assert result.copied == 1
    assert _frames_for(db_path=db_path, marker="beach") == _frames_for(db_path=db_path, marker="sunset")
    assert _group_for(db_path=db_path, marker="beach") == "beach"
    assert _group_for(db_path=db_path, marker="sunset") == "sunset"

def test_a_renamed_copy_is_recognised(tmp_path: Path, monkeypatch) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = _count_decodes(monkeypatch)
    _scan(folder=videos, db_path=db_path)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    result = _scan(folder=videos, db_path=db_path)
    assert calls["count"] == 1
    assert result.copied == 1
    assert _frames_for(db_path=db_path, marker="beach.mp4") == _frames_for(db_path=db_path, marker="sunset.mp4")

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
    calls = _count_decodes(monkeypatch)
    result = _scan(folder=videos, db_path=db_path)
    assert calls["count"] == 2
    assert result.copied == 0
    assert _frames_for(db_path=db_path, marker="beach.mp4") != _frames_for(db_path=db_path, marker="sunset.mp4")

def test_a_missing_or_changed_stored_copy_is_not_used(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    source = beach / "clip.mp4"
    write_solid_video(path=source, kind="checker", frame_count=12, fps=10.0)
    original = source.read_bytes()
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = _count_decodes(monkeypatch)
    _scan(folder=beach, db_path=db_path)
    (sunset / "clip.mp4").write_bytes(original)
    source.unlink()
    missing = _scan(folder=sunset, db_path=db_path)
    assert missing.copied == 0
    assert calls["count"] == 2
    changed_db = tmp_path / "changed.sqlite3"
    source.write_bytes(original)
    _scan(folder=beach, db_path=changed_db)
    write_solid_video(path=source, kind="circle", frame_count=16, fps=10.0)
    os.utime(source, ns=(source.stat().st_atime_ns, source.stat().st_mtime_ns + 1_000_000))
    hike = tmp_path / "hike"
    hike.mkdir()
    (hike / "clip.mp4").write_bytes(original)
    changed = _scan(folder=hike, db_path=changed_db)
    assert changed.copied == 0
    assert calls["count"] == 4

def test_a_different_sample_rate_is_decoded_again(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="stripes", frame_count=20, fps=10.0)
    shutil.copyfile(beach / "clip.mp4", sunset / "clip.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = _count_decodes(monkeypatch)
    _scan(folder=beach, db_path=db_path, sample_fps=2.0)
    result = _scan(folder=sunset, db_path=db_path, sample_fps=4.0)
    assert calls["count"] == 2
    assert result.copied == 0

def test_scanning_the_same_folder_again_reports_cached(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    first = _scan(folder=videos, db_path=db_path)
    before = dump_database(db_path)
    second = run_cli(["scan", str(videos), "--db", str(db_path)])
    assert first.scanned == 1
    assert first.copied == 1
    assert "copied 0" in second.stdout
    assert dump_database(db_path) == before
