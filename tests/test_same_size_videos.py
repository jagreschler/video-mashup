import shutil
from pathlib import Path

from scan_helpers import scan_videos
from video_builders import write_solid_video
from video_mashup.repositories.fingerprint_store import FingerprintStore
from video_mashup.repositories.same_size_videos import SameSizeVideos


def test_same_size_lookup_returns_other_paths_only(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=12, fps=10.0)
    shutil.copyfile(videos / "beach.mp4", videos / "sunset.mp4")
    write_solid_video(path=videos / "hike.mp4", kind="circle", frame_count=20, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=videos, db_path=db_path)
    store = FingerprintStore(path=str(db_path))
    with store:
        beach = store.find_video(path=str((videos / "beach.mp4").resolve()))
        lookup = SameSizeVideos(store=store)
        found = lookup.call(path=beach.path, file_size=beach.file_size)
    paths = []
    for video in found:
        paths.append(Path(video.path).name)
    assert paths == ["sunset.mp4"]
    assert found[0].file_size == beach.file_size


def test_same_size_lookup_returns_nothing_when_no_size_matches(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=videos, db_path=db_path)
    store = FingerprintStore(path=str(db_path))
    with store:
        lookup = SameSizeVideos(store=store)
        found = lookup.call(path=str((tmp_path / "sunset.mp4").resolve()), file_size=1)
    assert found == ()


def test_a_new_file_with_no_same_size_match_never_compares_contents(tmp_path: Path, monkeypatch) -> None:
    beach = tmp_path / "beach"
    sunset = tmp_path / "sunset"
    beach.mkdir()
    sunset.mkdir()
    write_solid_video(path=beach / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=sunset / "clip.mp4", kind="circle", frame_count=20, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_videos(folder=beach, db_path=db_path)
    calls = {"count": 0}

    def counting(*args, **kwargs):
        calls["count"] = calls["count"] + 1
        raise AssertionError("file contents should not be compared")

    monkeypatch.setattr("video_mashup.queries.find_identical_stored_video.filecmp.cmp", counting)
    result = scan_videos(folder=sunset, db_path=db_path)
    assert calls["count"] == 0
    assert result.scanned == 1
    assert result.copied == 0
