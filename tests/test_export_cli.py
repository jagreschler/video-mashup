import json
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def test_export_help_lists_options() -> None:
    result = run_cli(["export", "--help"])
    assert result.returncode == 0
    assert "--output" in result.stdout
    assert "--fps" in result.stdout
    assert "--name" in result.stdout


def test_scan_plan_export_writes_a_filmora_timeline(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "alpha.mp4", kind="checker", frame_count=80, fps=10.0)
    write_solid_video(path=videos / "beta.mp4", kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    scan_folder(folder=videos, db_path=db_path)
    planned = run_cli(
        [
            "plan",
            "--db",
            str(db_path),
            "--output",
            str(project),
            "--target-length",
            "6",
        ],
    )
    assert planned.returncode == 0, planned.stderr
    exported = run_cli(["export", str(project), "--output", str(output), "--name", "Night Cut"])
    assert exported.returncode == 0, exported.stderr
    assert output.is_file()
    assert "shots" in exported.stdout
    assert str(output) in exported.stdout
    text = output.read_text()
    assert 'xmeml version="4"' in text
    assert "Night Cut" in text


def test_export_errors_for_missing_file_bad_json_and_bad_shots(tmp_path: Path) -> None:
    missing = tmp_path / "missing.json"
    missing_result = run_cli(["export", str(missing)])
    assert missing_result.returncode == 1
    assert "missing.json" in missing_result.stderr

    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    bad_result = run_cli(["export", str(bad), "--output", str(tmp_path / "bad.xml")])
    assert bad_result.returncode == 1
    assert bad_result.stderr != ""

    empty = tmp_path / "empty.json"
    empty.write_text(json.dumps({"version": 1, "shots": []}))
    empty_result = run_cli(["export", str(empty), "--output", str(tmp_path / "empty.xml")])
    assert empty_result.returncode == 1
    assert "shot" in empty_result.stderr.lower()

    backwards = tmp_path / "backwards.json"
    backwards.write_text(
        json.dumps(
            {
                "version": 1,
                "shots": [
                    {"video_path": "clip.mp4", "in_seconds": 2.0, "out_seconds": 2.0},
                ],
            },
        ),
    )
    backwards_result = run_cli(
        ["export", str(backwards), "--output", str(tmp_path / "backwards.xml")],
    )
    assert backwards_result.returncode == 1
    assert backwards_result.stderr != ""

    good = tmp_path / "good.json"
    good.write_text(
        json.dumps(
            {
                "version": 1,
                "shots": [
                    {"video_path": "clip.mp4", "in_seconds": 0.0, "out_seconds": 1.0},
                ],
            },
        ),
    )
    fps_result = run_cli(
        ["export", str(good), "--fps", "0", "--output", str(tmp_path / "fps.xml")],
    )
    assert fps_result.returncode == 1
    assert "fps" in fps_result.stderr
