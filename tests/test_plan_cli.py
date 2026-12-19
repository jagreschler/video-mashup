import json
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def test_plan_help_lists_options() -> None:
    result = run_cli(["plan", "--help"])
    assert result.returncode == 0
    assert "--db" in result.stdout
    assert "--output" in result.stdout
    assert "--target-length" in result.stdout
    assert "--min-shot" in result.stdout
    assert "--max-shot" in result.stdout
    assert "--max-distance" in result.stdout
    assert "--different-dates" in result.stdout
    assert "--max-videos" in result.stdout


def test_plan_filters_videos_and_writes_json_summary(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "alpha.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "beta.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "gamma.mp4", kind="circle", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    output = tmp_path / "out" / "mashup.json"
    scan_folder(folder=videos, db_path=db_path)
    result = run_cli(
        [
            "plan",
            "alpha.mp4",
            "beta.mp4",
            "--db",
            str(db_path),
            "--output",
            str(output),
            "--target-length",
            "6",
        ],
    )
    assert result.returncode == 0, result.stderr
    plan = json.loads(output.read_text())
    assert plan["version"] == 1
    assert plan["settings"]["target_length_seconds"] == 6.0
    paths = {shot["video_path"] for shot in plan["shots"]}
    assert all(path.endswith("alpha.mp4") or path.endswith("beta.mp4") for path in paths)
    assert "gamma.mp4" not in "".join(paths)
    assert "shots" in result.stdout
    assert str(output) in result.stdout
    text = output.read_text()
    assert text.startswith("{\n")
    assert '  "version": 1' in text


def test_plan_errors_for_missing_db_unknown_video_and_bad_flags(tmp_path: Path) -> None:
    missing = tmp_path / "missing.sqlite3"
    missing_result = run_cli(["plan", "--db", str(missing), "--output", str(tmp_path / "mashup.json")])
    assert missing_result.returncode == 1
    assert str(missing) in missing_result.stderr

    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "only.mp4", kind="checker", frame_count=40, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    one = run_cli(["plan", "--db", str(db_path), "--output", str(tmp_path / "mashup.json")])
    assert one.returncode == 1
    assert "2" in one.stderr

    write_solid_video(path=videos / "second.mp4", kind="circle", frame_count=40, fps=10.0)
    scan_folder(folder=videos, db_path=db_path)
    unknown = run_cli(
        ["plan", "missing.mp4", "--db", str(db_path), "--output", str(tmp_path / "mashup.json")],
    )
    assert unknown.returncode == 1
    assert "missing.mp4" in unknown.stderr

    bad_target = run_cli(
        ["plan", "--db", str(db_path), "--target-length", "0", "--output", str(tmp_path / "a.json")],
    )
    bad_min = run_cli(
        ["plan", "--db", str(db_path), "--min-shot", "0.5", "--output", str(tmp_path / "b.json")],
    )
    bad_max = run_cli(
        [
            "plan",
            "--db",
            str(db_path),
            "--min-shot",
            "3",
            "--max-shot",
            "2",
            "--output",
            str(tmp_path / "c.json"),
        ],
    )
    bad_distance = run_cli(
        ["plan", "--db", str(db_path), "--max-distance", "65", "--output", str(tmp_path / "d.json")],
    )
    assert bad_target.returncode == 1
    assert bad_min.returncode == 1
    assert bad_max.returncode == 1
    assert bad_distance.returncode == 1
    assert "target-length" in bad_target.stderr
    assert "min-shot" in bad_min.stderr
    assert "max-shot" in bad_max.stderr
    assert "max-distance" in bad_distance.stderr

    bad_videos = run_cli(
        ["plan", "--db", str(db_path), "--max-videos", "1", "--output", str(tmp_path / "e.json")],
    )
    assert bad_videos.returncode == 1
    assert "max-videos" in bad_videos.stderr
