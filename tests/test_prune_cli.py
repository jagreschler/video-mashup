from pathlib import Path

from db_helpers import frame_rows
from db_helpers import video_rows
from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def test_prune_help_lists_db() -> None:
    result = run_cli(["prune", "--help"])
    assert result.returncode == 0
    assert "--db" in result.stdout


def test_prune_removes_missing_video_and_is_idempotent(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    keep = videos / "keep.mp4"
    gone = videos / "gone.mp4"
    write_solid_video(path=keep, kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=gone, kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    before_videos = video_rows(db_path)
    before_frames = frame_rows(db_path)
    gone_id = None
    keep_id = None
    for row in before_videos:
        if row["path"].endswith("gone.mp4"):
            gone_id = row["id"]
        if row["path"].endswith("keep.mp4"):
            keep_id = row["id"]
    gone.unlink()
    first = run_cli(["prune", "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    assert "Removed 1 missing video" in first.stdout
    after_videos = video_rows(db_path)
    after_frames = frame_rows(db_path)
    remaining_ids = []
    for row in after_videos:
        remaining_ids.append(row["id"])
    assert keep_id in remaining_ids
    assert gone_id not in remaining_ids
    remaining_frame_ids = []
    for row in after_frames:
        remaining_frame_ids.append(row["video_id"])
    assert gone_id not in remaining_frame_ids
    keep_frames_before = 0
    keep_frames_after = 0
    for row in before_frames:
        if row["video_id"] == keep_id:
            keep_frames_before = keep_frames_before + 1
    for row in after_frames:
        if row["video_id"] == keep_id:
            keep_frames_after = keep_frames_after + 1
    assert keep_frames_after == keep_frames_before
    assert keep_frames_after > 0
    second = run_cli(["prune", "--db", str(db_path)])
    assert second.returncode == 0, second.stderr
    assert "Removed 0 missing videos" in second.stdout
    assert len(video_rows(db_path)) == len(after_videos)
    assert len(frame_rows(db_path)) == len(after_frames)


def test_prune_folder_only_touches_that_subfolder(tmp_path: Path) -> None:
    root = tmp_path / "videos"
    inside = root / "inside"
    outside = root / "outside"
    inside.mkdir(parents=True)
    outside.mkdir()
    write_solid_video(path=inside / "gone-inside.mp4", kind="checker", frame_count=8, fps=10.0)
    write_solid_video(path=outside / "gone-outside.mp4", kind="circle", frame_count=8, fps=10.0)
    write_solid_video(path=outside / "keep-outside.mp4", kind="stripes", frame_count=8, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=root, db_path=db_path)
    (inside / "gone-inside.mp4").unlink()
    (outside / "gone-outside.mp4").unlink()
    result = run_cli(["prune", str(inside), "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    paths = []
    for row in video_rows(db_path):
        paths.append(Path(row["path"]).name)
    assert "gone-inside.mp4" not in paths
    assert "gone-outside.mp4" in paths
    assert "keep-outside.mp4" in paths
