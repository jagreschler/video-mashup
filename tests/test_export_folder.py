import json
from pathlib import Path

from scan_helpers import run_cli
from video_builders import write_solid_video


def _project(*, path: Path, video: Path) -> None:
    payload = {
        "version": 1,
        "shots": [
            {"video_path": str(video), "in_seconds": 0.0, "out_seconds": 2.0},
            {"video_path": str(video), "in_seconds": 2.0, "out_seconds": 3.5},
        ],
    }
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _folder(tmp_path: Path) -> Path:
    videos = tmp_path / "videos"
    videos.mkdir()
    sunset = videos / "sunset.mp4"
    beach = videos / "beach.mp4"
    write_solid_video(path=sunset, kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=beach, kind="circle", frame_count=40, fps=10.0)
    folder = tmp_path / "pairs"
    folder.mkdir()
    _project(path=folder / "sunset-a__sunset-b.json", video=sunset)
    _project(path=folder / "beach-a__beach-b.json", video=beach)
    nested = folder / "nested"
    nested.mkdir()
    _project(path=nested / "hike-a__hike-b.json", video=sunset)
    (folder / "notes.txt").write_text("ignore\n")
    return folder


def test_export_folder_writes_xml_beside_each_json(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    result = run_cli(["export", str(folder)])
    assert result.returncode == 0, result.stderr
    sunset_xml = folder / "sunset-a__sunset-b.xml"
    beach_xml = folder / "beach-a__beach-b.xml"
    assert sunset_xml.is_file()
    assert beach_xml.is_file()
    assert (folder / "nested" / "hike-a__hike-b.xml").exists() is False
    assert "sunset-a__sunset-b" in sunset_xml.read_text()
    assert "beach-a__beach-b" in beach_xml.read_text()
    assert "2" in result.stdout
    assert str(folder) in result.stdout
    again = run_cli(["export", str(folder)])
    assert again.returncode == 0, again.stderr
    assert sunset_xml.is_file()


def test_export_folder_output_dir_and_name_and_empty(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    output = tmp_path / "xml"
    exported = run_cli(["export", str(folder), "--output", str(output)])
    assert exported.returncode == 0, exported.stderr
    assert (output / "sunset-a__sunset-b.xml").is_file()
    assert (output / "beach-a__beach-b.xml").is_file()
    assert (folder / "sunset-a__sunset-b.xml").exists() is False
    named = run_cli(["export", str(folder), "--name", "Night Cut"])
    assert named.returncode == 1
    assert "--name cannot be used when exporting a folder" in named.stderr
    empty = tmp_path / "empty"
    empty.mkdir()
    missing = run_cli(["export", str(empty)])
    assert missing.returncode == 0, missing.stderr
    assert f"No mash-up JSON files found in {empty}." in missing.stdout


def test_export_single_json_file_is_unchanged(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    project = folder / "sunset-a__sunset-b.json"
    output = tmp_path / "one.xml"
    result = run_cli(["export", str(project), "--output", str(output), "--name", "Sunset Cut"])
    assert result.returncode == 0, result.stderr
    assert output.is_file()
    assert "Sunset Cut" in output.read_text()
