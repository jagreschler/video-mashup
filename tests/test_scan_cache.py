import os
from pathlib import Path

from db_helpers import dump_database
from db_helpers import frame_rows
from db_helpers import video_rows
from video_builders import write_solid_video
from video_mashup.commands.sample_video_frames import SampleVideoFrames
from video_mashup.commands.scan_videos import ScanVideos


def scan_folder(*, folder: Path, db_path: Path, sample_fps: float = 2.0):
    scanner = ScanVideos()
    return scanner.call(folder=str(folder), sample_fps=sample_fps, db_path=str(db_path))


def test_second_scan_skips_unchanged_videos_and_leaves_db_identical(
    tmp_path: Path,
    monkeypatch,
) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=20, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    calls = {"count": 0}
    real_call = SampleVideoFrames.call

    def counting(self, **kwargs):
        calls["count"] = calls["count"] + 1
        return real_call(self, **kwargs)

    monkeypatch.setattr(SampleVideoFrames, "call", counting)

    first = scan_folder(folder=videos, db_path=db_path)
    first_dump = dump_database(db_path)
    second = scan_folder(folder=videos, db_path=db_path)
    second_dump = dump_database(db_path)

    assert first.scanned == 1
    assert first.cached == 0
    assert calls["count"] == 1
    assert second.scanned == 0
    assert second.cached == 1
    assert first_dump == second_dump
    assert second.frames_stored == first.frames_stored


def test_changed_video_is_rescanned_and_frames_are_replaced(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    clip = videos / "clip.mp4"
    write_solid_video(path=clip, kind="checker", frame_count=10, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"

    scan_folder(folder=videos, db_path=db_path, sample_fps=2.0)
    first_frames = frame_rows(db_path)
    first_video = video_rows(db_path)[0]
    write_solid_video(path=clip, kind="circle", frame_count=20, fps=10.0)
    os.utime(clip, ns=(clip.stat().st_atime_ns, clip.stat().st_mtime_ns + 1_000_000))

    result = scan_folder(folder=videos, db_path=db_path, sample_fps=2.0)
    second_frames = frame_rows(db_path)
    second_video = video_rows(db_path)[0]

    assert result.scanned == 1
    assert result.cached == 0
    assert len(video_rows(db_path)) == 1
    assert second_video["path"] == first_video["path"]
    assert second_video["file_size"] == clip.stat().st_size
    assert second_video["mtime_ns"] == clip.stat().st_mtime_ns
    assert len(second_frames) != len(first_frames) or second_frames[0]["fingerprint"] != first_frames[0]["fingerprint"]
    video_ids = set()
    for frame in second_frames:
        video_ids.add(frame["video_id"])
    assert video_ids == {second_video["id"]}


def test_changed_sample_fps_rescans_and_replaces_frames(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="stripes", frame_count=20, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"

    scan_folder(folder=videos, db_path=db_path, sample_fps=1.0)
    slow_count = len(frame_rows(db_path))
    result = scan_folder(folder=videos, db_path=db_path, sample_fps=4.0)
    fast_frames = frame_rows(db_path)
    stored = video_rows(db_path)[0]

    assert result.scanned == 1
    assert result.cached == 0
    assert stored["sample_fps"] == 4.0
    assert len(fast_frames) > slow_count
    assert len(video_rows(db_path)) == 1
