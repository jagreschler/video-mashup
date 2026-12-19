import json
import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video


def _scan_named(tmp_path: Path, names: tuple[str, ...], kind: str = "checker") -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in names:
        write_solid_video(path=videos / name, kind=kind, frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    return db_path


def _plan(db_path: Path, output: Path, extra: list[str]) -> dict:
    arguments = ["plan", "--db", str(db_path), "--output", str(output), "--target-length", "6", "--no-refine"]
    arguments.extend(extra)
    result = run_cli(arguments)
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text())


def _paths(plan: dict) -> set[str]:
    found = set()
    for shot in plan["shots"]:
        found.add(shot["video_path"])
    return found


def test_plan_twice_records_history_and_picks_an_unused_combo(tmp_path: Path) -> None:
    db_path = _scan_named(tmp_path, ("beach.mp4", "sunset.mp4", "hike.mp4", "city.mp4"))
    first = _plan(db_path, tmp_path / "first.json", ["--max-videos", "2"])
    second = _plan(db_path, tmp_path / "second.json", ["--max-videos", "2"])
    assert _paths(first) != _paths(second)
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT combo_key, project_path, xml_path FROM mashups ORDER BY id").fetchall()
    connection.close()
    assert len(rows) == 2
    assert rows[0][1] == str((tmp_path / "first.json").resolve())
    assert rows[1][1] == str((tmp_path / "second.json").resolve())
    assert rows[0][2] is None
    assert json.loads(rows[0][0]) == sorted(_paths(first))


def test_export_records_xml_path_on_saved_mashup(tmp_path: Path) -> None:
    db_path = _scan_named(tmp_path, ("beach.mp4", "sunset.mp4"))
    project = tmp_path / "mashup.json"
    xml_path = tmp_path / "mashup.xml"
    _plan(db_path, project, [])
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    connection = sqlite3.connect(db_path)
    row = connection.execute("SELECT project_path, xml_path FROM mashups").fetchone()
    connection.close()
    assert row is not None
    assert row[0] == str(project.resolve())
    assert row[1] == str(xml_path.resolve())


def test_candidates_html_marks_used_pair_and_leaves_unused_pair_plain(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "beach.mp4", kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=videos / "sunset.mp4", kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=videos / "hike.mp4", kind="circle", frame_count=40, fps=10.0)
    write_solid_video(path=videos / "city.mp4", kind="circle", frame_count=40, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    project = tmp_path / "beach-sunset.json"
    planned = run_cli(
        ["plan", "beach.mp4", "sunset.mp4", "--db", str(db_path), "--output", str(project), "--target-length", "6", "--no-refine"],
    )
    assert planned.returncode == 0, planned.stderr
    report = tmp_path / "candidates.html"
    before = run_cli(["candidates", "--db", str(db_path), "--report", str(report), "--no-open", "--no-visual-score"])
    assert before.returncode == 0, before.stderr
    html = report.read_text()
    assert "Already used in mash-up" in html
    assert str(project.resolve()) in html
    sections = html.split('<section class="pair">')
    used_sections = [section for section in sections if "beach.mp4" in section and "sunset.mp4" in section]
    unused_sections = [section for section in sections if "hike.mp4" in section and "city.mp4" in section]
    assert len(used_sections) == 1
    assert "Already used in mash-up" in used_sections[0]
    assert len(unused_sections) == 1
    assert "Already used in mash-up" not in unused_sections[0]
    xml_path = tmp_path / "beach-sunset.xml"
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    after = run_cli(["candidates", "--db", str(db_path), "--report", str(report), "--no-open", "--no-visual-score"])
    assert after.returncode == 0, after.stderr
    exported_html = report.read_text()
    assert "Already used in mash-up" in exported_html
    assert str(xml_path.resolve()) in exported_html
    assert str(project.resolve()) not in exported_html
