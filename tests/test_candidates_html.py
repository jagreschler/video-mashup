from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def test_html_report_embeds_thumbnails_and_escapes_names(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "a&b.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=videos / "copy.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "out" / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)

    first = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open"],
    )
    second = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open"],
    )

    assert first.returncode == 0
    assert second.returncode == 0
    html = report.read_text()
    assert "data:image/jpeg;base64," in html
    assert "a&amp;b.mp4" in html
    assert "a&b.mp4" not in html
    assert "distance:" in html
    assert "0:00.00" in html
    assert first.stdout == second.stdout
    assert report.read_text() == html


def test_html_report_handles_a_missing_source_video(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    left = videos / "left.mp4"
    right = videos / "right.mp4"
    write_solid_video(path=left, kind="circle", frame_count=12, fps=10.0)
    write_solid_video(path=right, kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)
    left.unlink()

    result = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open"],
    )

    assert result.returncode == 0
    html = report.read_text()
    assert "Video file not found" in html
    assert "data:image/jpeg;base64," in html
