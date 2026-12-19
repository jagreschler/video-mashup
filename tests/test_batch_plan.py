import json
import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def _library(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return db_path


def _paths(project: Path) -> set[str]:
    plan = json.loads(project.read_text())
    found = set()
    for shot in plan["shots"]:
        found.add(shot["video_path"])
    return found


def test_plan_count_writes_distinct_mashups_and_records_history(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    folder = tmp_path / "batch"
    result = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    first = folder / "mashup-01.json"
    second = folder / "mashup-02.json"
    assert first.is_file() and second.is_file()
    assert _paths(first) != _paths(second)
    assert "mashup-01.json" in result.stdout and "mashup-02.json" in result.stdout
    assert "2" in result.stdout and str(folder) in result.stdout
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT project_path FROM mashups ORDER BY id").fetchall()
    connection.close()
    assert len(rows) == 2


def test_plan_output_dir_rerun_keeps_earlier_mashups(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    folder = tmp_path / "batch"
    first = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert first.returncode == 0, first.stderr
    before_one = (folder / "mashup-01.json").read_text()
    before_two = (folder / "mashup-02.json").read_text()
    again = run_cli(
        ["plan", "--db", str(db_path), "--count", "1", "--output-dir", str(folder), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert again.returncode == 0, again.stderr
    assert (folder / "mashup-01.json").read_text() == before_one
    assert (folder / "mashup-02.json").read_text() == before_two
    third = folder / "mashup-03.json"
    assert third.is_file()
    assert _paths(third) != _paths(folder / "mashup-01.json")
    assert _paths(third) != _paths(folder / "mashup-02.json")


def test_plan_rejects_bad_count_and_pairs_dir_combination(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    zero = run_cli(["plan", "--db", str(db_path), "--count", "0"])
    assert zero.returncode != 0
    assert "count" in zero.stderr
    mixed = run_cli(["plan", "--db", str(db_path), "--pairs-dir", str(tmp_path / "pairs"), "--count", "2"])
    assert mixed.returncode != 0
    assert "pairs-dir" in mixed.stderr


def test_export_writes_xml_for_each_batch_plan(tmp_path: Path) -> None:
    db_path = _library(tmp_path)
    folder = tmp_path / "batch"
    planned = run_cli(
        ["plan", "--db", str(db_path), "--count", "2", "--output-dir", str(folder), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert planned.returncode == 0, planned.stderr
    exported = run_cli(["export", str(folder), "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    assert (folder / "mashup-01.xml").is_file()
    assert (folder / "mashup-02.xml").is_file()
