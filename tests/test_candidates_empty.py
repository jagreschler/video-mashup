from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def test_no_matches_still_writes_an_empty_html_report(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "checker.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=videos / "circle.mp4", kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)

    result = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(report), "--no-open"],
    )

    assert result.returncode == 0
    assert "No match-cut candidates found." in result.stdout
    html = report.read_text()
    assert "No match-cut candidates found." in html
    assert "max-distance" in html or "Max distance" in html or "10" in html
