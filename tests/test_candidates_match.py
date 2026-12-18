from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from scan_helpers import write_two_scene_video
from video_builders import write_solid_video


def test_matching_videos_rank_above_an_unrelated_video(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_two_scene_video(path=videos / "alpha.mp4", first="checker", second="circle")
    write_two_scene_video(path=videos / "beta.mp4", first="checker", second="circle")
    write_solid_video(path=videos / "other.mp4", kind="stripes", frame_count=40, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)

    result = run_cli(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(report),
            "--no-open",
        ],
    )

    assert result.returncode == 0
    text = result.stdout
    assert "alpha.mp4" in text
    assert "beta.mp4" in text
    alpha_at = text.find("alpha.mp4")
    other_at = text.find("other.mp4")
    assert alpha_at != -1
    if other_at != -1:
        assert alpha_at < other_at
    html = report.read_text()
    assert "alpha.mp4" in html
    assert "beta.mp4" in html
    assert "other.mp4" not in html or html.find("alpha.mp4") < html.find("other.mp4")


def test_nearby_matching_frames_count_as_one_cut(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "left.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=videos / "right.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path, fps=2.0)

    result = run_cli(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(report),
            "--no-open",
        ],
    )

    assert result.returncode == 0
    assert "1 distinct" in result.stdout or "1 cut" in result.stdout
    html = report.read_text()
    assert html.count(" · distance:") == 1
