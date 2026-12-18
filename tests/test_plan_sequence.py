import json
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def _plan(tmp_path: Path, extra: list[str]) -> dict:
    report = tmp_path / "mashup.json"
    arguments = ["plan", "--db", str(tmp_path / "fingerprints.sqlite3"), "--output", str(report)]
    arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(report.read_text())


def _scan_pair(tmp_path: Path, left: str, right: str, frames: int = 80) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "left.mp4", kind=left, frame_count=frames, fps=10.0)
    write_solid_video(path=videos / "right.mp4", kind=right, frame_count=frames, fps=10.0)
    scan_folder(folder=videos, db_path=tmp_path / "fingerprints.sqlite3")


def test_plan_respects_shot_bounds_and_never_repeats_a_video(tmp_path: Path) -> None:
    _scan_pair(tmp_path, "checker", "checker")
    plan = _plan(tmp_path, ["--target-length", "12", "--min-shot", "2", "--max-shot", "5"])
    shots = plan["shots"]
    assert len(shots) >= 2
    for shot in shots[:-1]:
        assert shot["duration_seconds"] >= 2.0
        assert shot["duration_seconds"] <= 5.0
    for index in range(len(shots) - 1):
        assert shots[index]["video_path"] != shots[index + 1]["video_path"]
        assert shots[index]["transition_out"] is not None


def test_plan_hits_target_length_for_short_and_long_targets(tmp_path: Path) -> None:
    _scan_pair(tmp_path, "checker", "circle", frames=80)
    short = _plan(tmp_path, ["--target-length", "3", "--min-shot", "2", "--max-shot", "5"])
    assert short["total_duration_seconds"] == 3.0
    long_path = tmp_path / "long.json"
    result = run_cli(
        [
            "plan",
            "--db",
            str(tmp_path / "fingerprints.sqlite3"),
            "--output",
            str(long_path),
            "--target-length",
            "10",
            "--min-shot",
            "2",
            "--max-shot",
            "5",
        ],
    )
    assert result.returncode == 0, result.stderr
    long_plan = json.loads(long_path.read_text())
    assert long_plan["total_duration_seconds"] == 10.0


def test_plan_prefers_match_cuts_and_falls_back_when_needed(tmp_path: Path) -> None:
    _scan_pair(tmp_path, "checker", "checker")
    matched = _plan(tmp_path, ["--target-length", "8", "--max-distance", "10"])
    match_types = [shot["transition_out"]["type"] for shot in matched["shots"] if shot["transition_out"]]
    assert match_types
    assert all(kind == "match" for kind in match_types)

    other = tmp_path / "other"
    other.mkdir()
    videos = other / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "checker.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "stripes.mp4", kind="stripes", frame_count=80, fps=10.0)
    db_path = other / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    output = other / "mashup.json"
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "8", "--max-distance", "10"],
    )
    assert result.returncode == 0, result.stderr
    fallen = json.loads(output.read_text())
    fallback_types = [
        shot["transition_out"]["type"] for shot in fallen["shots"] if shot["transition_out"]
    ]
    assert fallback_types
    assert all(kind == "fallback" for kind in fallback_types)
