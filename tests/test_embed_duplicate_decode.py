import os
import shutil
from pathlib import Path

from embed_helpers import FakeEmbedFrames
from embed_helpers import clear_embedding
from embed_helpers import embed_videos
from embed_helpers import embeddings_for
from scan_helpers import scan_videos
from video_builders import write_solid_video


def test_same_size_different_contents_are_embedded_normally(tmp_path: Path) -> None:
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
    scan_videos(folder=videos, db_path=db_path)
    fake = FakeEmbedFrames()
    result = embed_videos(db_path=db_path, fake=fake)
    assert fake.calls == 2
    assert result.videos_embedded == 2
    assert result.videos_copied == 0


def test_a_missing_stored_source_is_not_used(tmp_path: Path) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    source = beach / "clip.mp4"
    write_solid_video(path=source, kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=beach, db_path=db_path)
    fake = FakeEmbedFrames()
    embed_videos(db_path=db_path, fake=fake)
    shutil.copyfile(source, sunset / "clip.mp4")
    scan_videos(folder=sunset, db_path=db_path)
    source.unlink()
    result = embed_videos(db_path=db_path, fake=fake)
    assert fake.calls == 2
    assert result.videos_copied == 0
    assert result.videos_embedded == 1


def test_a_changed_stored_source_is_not_used(tmp_path: Path) -> None:
    beach = tmp_path / "beach"
    hike = tmp_path / "hike"
    beach.mkdir()
    hike.mkdir()
    source = beach / "clip.mp4"
    write_solid_video(path=source, kind="checker", frame_count=12, fps=10.0)
    original = source.read_bytes()
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=beach, db_path=db_path)
    fake = FakeEmbedFrames()
    embed_videos(db_path=db_path, fake=fake)
    write_solid_video(path=source, kind="circle", frame_count=16, fps=10.0)
    os.utime(source, ns=(source.stat().st_atime_ns, source.stat().st_mtime_ns + 1_000_000))
    (hike / "clip.mp4").write_bytes(original)
    scan_videos(folder=hike, db_path=db_path)
    result = embed_videos(db_path=db_path, fake=fake)
    assert fake.calls == 2
    assert result.videos_copied == 0
    assert result.videos_embedded == 1


def test_missing_source_embeddings_leave_those_frames_to_embed(tmp_path: Path) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(beach / "clip.mp4", sunset / "clip.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=beach, db_path=db_path, group="beach")
    scan_videos(folder=sunset, db_path=db_path, group="sunset")
    fake = FakeEmbedFrames()
    embed_videos(db_path=db_path, fake=fake, group="beach")
    beach_frames = embeddings_for(db_path=db_path, marker="beach")
    missing_time = beach_frames[0][0]
    clear_embedding(db_path=db_path, marker="beach", time=missing_time)
    result = embed_videos(db_path=db_path, fake=fake, group="sunset")
    sunset_frames = embeddings_for(db_path=db_path, marker="sunset")
    source_by_time = {}
    for time, embedding in embeddings_for(db_path=db_path, marker="beach"):
        source_by_time[time] = embedding
    copied = 0
    remaining = None
    for time, embedding in sunset_frames:
        if time == missing_time:
            remaining = embedding
        else:
            assert embedding == source_by_time[time]
            copied = copied + 1
    assert result.videos_copied == 1
    assert result.videos_embedded == 1
    assert fake.calls == 2
    assert remaining is not None
    assert copied == len(beach_frames) - 1
