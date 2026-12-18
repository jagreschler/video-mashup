from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.entry_points.cli import main


def test_candidates_help_lists_options() -> None:
    result = run_cli(["candidates", "--help"])
    assert result.returncode == 0
    assert "--db" in result.stdout
    assert "--max-distance" in result.stdout
    assert "--top-pairs" in result.stdout
    assert "--top-cuts" in result.stdout
    assert "--report" in result.stdout
    assert "--no-open" in result.stdout
    assert "--different-dates" in result.stdout


def test_no_open_skips_the_browser(tmp_path: Path, monkeypatch) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "left.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=videos / "right.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)
    opened: list[str] = []

    def fake_open(url: str, new: int = 0, autoraise: bool = True) -> bool:
        opened.append(url)
        return True

    monkeypatch.setattr("webbrowser.open", fake_open)
    main(
        [
            "candidates",
            "--db",
            str(db_path),
            "--report",
            str(report),
            "--no-open",
        ],
    )
    assert opened == []
    assert report.is_file()


def test_missing_database_exits_with_error(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    report = tmp_path / "candidates.html"
    result = run_cli(
        ["candidates", "--db", str(missing), "--report", str(report), "--no-open"],
    )
    assert result.returncode == 1
    assert str(missing) in result.stderr
    assert result.stdout == ""
    assert report.exists() is False


def test_invalid_candidate_flags_exit_with_error(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=8, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    report = tmp_path / "candidates.html"
    scan_folder(folder=videos, db_path=db_path)

    distance_low = run_cli(
        ["candidates", "--db", str(db_path), "--max-distance", "-1", "--report", str(report), "--no-open"],
    )
    distance_high = run_cli(
        ["candidates", "--db", str(db_path), "--max-distance", "65", "--report", str(report), "--no-open"],
    )
    pairs = run_cli(
        ["candidates", "--db", str(db_path), "--top-pairs", "0", "--report", str(report), "--no-open"],
    )
    cuts = run_cli(
        ["candidates", "--db", str(db_path), "--top-cuts", "0", "--report", str(report), "--no-open"],
    )

    assert distance_low.returncode == 1
    assert distance_high.returncode == 1
    assert pairs.returncode == 1
    assert cuts.returncode == 1
    assert "max-distance" in distance_low.stderr
    assert "max-distance" in distance_high.stderr
    assert "top-pairs" in pairs.stderr
    assert "top-cuts" in cuts.stderr
