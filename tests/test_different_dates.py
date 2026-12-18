import json
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.queries.find_video_date import FindVideoDate


def _scan_dated(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "2023-07-12-a.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "2023-07-12-b.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "2024-01-02-c.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return db_path


def test_candidates_different_dates_skips_same_day_pairs(tmp_path: Path) -> None:
    db_path = _scan_dated(tmp_path)
    default_report = tmp_path / "default.html"
    flagged_report = tmp_path / "flagged.html"
    default = run_cli(
        ["candidates", "--db", str(db_path), "--report", str(default_report), "--no-open"],
    )
    flagged = run_cli(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(flagged_report),
            "--no-open",
            "--different-dates",
        ],
    )
    assert default.returncode == 0, default.stderr
    assert flagged.returncode == 0, flagged.stderr
    default_text = default.stdout
    default_same = (
        "2023-07-12-a.mp4 <-> 2023-07-12-b.mp4" in default_text
        or "2023-07-12-b.mp4 <-> 2023-07-12-a.mp4" in default_text
    )
    assert default_same is True
    flagged_text = flagged.stdout
    assert "2023-07-12-a.mp4 <-> 2023-07-12-b.mp4" not in flagged_text
    assert "2023-07-12-b.mp4 <-> 2023-07-12-a.mp4" not in flagged_text
    flagged_cross = (
        "2024-01-02-c.mp4" in flagged_text
        and ("2023-07-12-a.mp4" in flagged_text or "2023-07-12-b.mp4" in flagged_text)
    )
    assert flagged_cross is True
    html = flagged_report.read_text()
    assert "2023-07-12-a.mp4 ↔ 2023-07-12-b.mp4" not in html
    assert "2023-07-12-b.mp4 ↔ 2023-07-12-a.mp4" not in html


def test_plan_different_dates_never_cuts_same_day(tmp_path: Path) -> None:
    db_path = _scan_dated(tmp_path)
    output = tmp_path / "mashup.json"
    result = run_cli(
        [
            "plan",
            "--db",
            str(db_path),
            "--output",
            str(output),
            "--target-length",
            "12",
            "--different-dates",
        ],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    finder = FindVideoDate()
    shots = plan["shots"]
    assert len(shots) >= 2
    dates = []
    for shot in shots:
        dates.append(finder.call(path=shot["video_path"], mtime_ns=1))
    for index in range(len(shots) - 1):
        assert dates[index] != dates[index + 1]
        assert shots[index]["video_path"] != shots[index + 1]["video_path"]
    assert "2023-07-12" in dates
    assert "2024-01-02" in dates
