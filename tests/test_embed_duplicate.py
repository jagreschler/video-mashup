import shutil
from pathlib import Path

from embed_helpers import FakeEmbedFrames
from embed_helpers import dump_embeddings
from embed_helpers import embed_videos
from embed_helpers import embeddings_for
from scan_helpers import scan_videos
from video_builders import write_solid_video


def test_an_identical_copy_in_another_group_copies_embeddings(tmp_path: Path) -> None:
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
    first = embed_videos(db_path=db_path, fake=fake, group="beach")
    second = embed_videos(db_path=db_path, fake=fake, group="sunset")
    assert first.videos_embedded == 1
    assert fake.calls == 1
    assert second.videos_copied == 1
    assert second.videos_embedded == 0
    assert embeddings_for(db_path=db_path, marker="beach") == embeddings_for(db_path=db_path, marker="sunset")


def test_two_identical_copies_in_one_run_embed_once(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="circle", frame_count=12, fps=10.0)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=videos, db_path=db_path)
    fake = FakeEmbedFrames()
    result = embed_videos(db_path=db_path, fake=fake)
    assert fake.calls == 1
    assert result.videos_embedded == 1
    assert result.videos_copied == 1
    assert embeddings_for(db_path=db_path, marker="beach.mp4") == embeddings_for(db_path=db_path, marker="sunset.mp4")


def test_a_renamed_copy_reuses_embeddings(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="stripes", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=videos, db_path=db_path)
    fake = FakeEmbedFrames()
    embed_videos(db_path=db_path, fake=fake)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    scan_videos(folder=videos, db_path=db_path)
    result = embed_videos(db_path=db_path, fake=fake)
    assert fake.calls == 1
    assert result.videos_copied == 1
    assert result.videos_embedded == 0
    assert embeddings_for(db_path=db_path, marker="beach.mp4") == embeddings_for(db_path=db_path, marker="sunset.mp4")


def test_embedding_again_changes_nothing(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=videos, db_path=db_path)
    fake = FakeEmbedFrames()
    embed_videos(db_path=db_path, fake=fake)
    before = dump_embeddings(db_path)
    second_fake = FakeEmbedFrames()
    second = embed_videos(db_path=db_path, fake=second_fake)
    assert second_fake.calls == 0
    assert second.videos_embedded == 0
    assert second.videos_copied == 0
    assert dump_embeddings(db_path) == before


def test_a_missing_pending_file_is_skipped(tmp_path: Path) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="circle", frame_count=12, fps=10.0)
    shutil.copyfile(beach / "clip.mp4", sunset / "clip.mp4")
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=beach, db_path=db_path, group="beach")
    scan_videos(folder=sunset, db_path=db_path, group="sunset")
    fake = FakeEmbedFrames()
    embed_videos(db_path=db_path, fake=fake, group="beach")
    (sunset / "clip.mp4").unlink()
    result = embed_videos(db_path=db_path, fake=fake, group="sunset")
    assert result.videos_skipped == 1
    assert result.videos_copied == 0
    assert fake.calls == 1
