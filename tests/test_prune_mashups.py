import json
import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def _scan(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return db_path


def _plan(db_path: Path, output: Path) -> dict:
    result = run_cli(
        ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--max-videos", "2", "--no-refine"],
    )
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def _paths(plan: dict) -> set[str]:
    found = set()
    for shot in plan["shots"]:
        found.add(shot["video_path"])
    return found


def _rows(db_path: Path) -> list[tuple]:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT id, project_path, xml_path FROM mashups ORDER BY id").fetchall()
    connection.close()
    return rows


def test_prune_removes_mashup_when_project_and_xml_are_gone(tmp_path: Path) -> None:
    db_path = _scan(tmp_path)
    project = tmp_path / "beach-cut.json"
    xml_path = tmp_path / "beach-cut.xml"
    _plan(db_path, project)
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    project.unlink()
    xml_path.unlink()
    first = run_cli(["prune", "--db", str(db_path)])
    assert first.returncode == 0, first.stderr
    assert "removed 1 missing mash-up" in first.stdout
    assert _rows(db_path) == []
    second = run_cli(["prune", "--db", str(db_path)])
    assert second.returncode == 0, second.stderr
    assert "removed 0 missing mash-ups" in second.stdout
    assert _rows(db_path) == []


def test_prune_clears_missing_xml_and_keeps_existing_project(tmp_path: Path) -> None:
    db_path = _scan(tmp_path)
    project = tmp_path / "sunset-cut.json"
    xml_path = tmp_path / "sunset-cut.xml"
    _plan(db_path, project)
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    xml_path.unlink()
    result = run_cli(["prune", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    rows = _rows(db_path)
    assert len(rows) == 1
    assert rows[0][1] == str(project.resolve())
    assert rows[0][2] is None
    assert project.is_file()


def test_prune_keeps_mashup_when_xml_still_exists(tmp_path: Path) -> None:
    db_path = _scan(tmp_path)
    project = tmp_path / "hike-cut.json"
    xml_path = tmp_path / "hike-cut.xml"
    _plan(db_path, project)
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    project.unlink()
    result = run_cli(["prune", "--db", str(db_path)])
    assert result.returncode == 0, result.stderr
    rows = _rows(db_path)
    assert len(rows) == 1
    assert rows[0][2] == str(xml_path.resolve())
    assert xml_path.is_file()


def test_plan_reuses_combo_after_prune_removes_deleted_mashup(tmp_path: Path) -> None:
    db_path = _scan(tmp_path)
    first_path = tmp_path / "first.json"
    first = _plan(db_path, first_path)
    first_path.unlink()
    pruned = run_cli(["prune", "--db", str(db_path)])
    assert pruned.returncode == 0, pruned.stderr
    second = _plan(db_path, tmp_path / "second.json")
    assert _paths(second) == _paths(first)
    assert len(_rows(db_path)) == 1
