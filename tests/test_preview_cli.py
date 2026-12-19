import json
from pathlib import Path

from scan_helpers import run_cli
from video_builders import write_solid_video


def _project(*, path: Path, shots: list[dict], song_name: str | None = None) -> None:
    payload = {"version": 1, "shots": shots}
    if song_name is not None:
        payload["song_name"] = song_name
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _shot(*, video: Path, start: float, end: float) -> dict:
    return {"video_path": str(video), "in_seconds": start, "out_seconds": end}


def test_preview_folder_writes_gallery_sorted_by_filename(tmp_path: Path) -> None:
    beach = tmp_path / "beach.mp4"
    hike = tmp_path / "hike.mp4"
    write_solid_video(path=beach, kind="checker", frame_count=40, fps=10.0)
    write_solid_video(path=hike, kind="circle", frame_count=40, fps=10.0)
    folder = tmp_path / "mashups"
    folder.mkdir()
    _project(
        path=folder / "mashup-002.json",
        shots=[_shot(video=hike, start=0.0, end=2.0)],
    )
    _project(
        path=folder / "mashup-001.json",
        song_name="summer-breeze",
        shots=[
            _shot(video=beach, start=0.0, end=1.5),
            _shot(video=hike, start=1.0, end=3.0),
        ],
    )
    result = run_cli(["preview", str(folder), "--no-open"])
    assert result.returncode == 0, result.stderr
    report = folder / "preview.html"
    assert report.is_file() is True
    html = report.read_text()
    first = html.find("mashup-001")
    second = html.find("mashup-002")
    assert first != -1 and second != -1
    assert first < second
    assert "mashup-001.xml" in html
    assert "summer-breeze" in html
    assert "beach.mp4" in html
    assert "hike.mp4" in html
    assert "2 clips" in html
    assert "3.5 seconds" in html
    assert "1.5s" in html
    assert "3.500" not in html
    assert "data:image/jpeg;base64," in html
    again = run_cli(["preview", str(folder), "--no-open"])
    assert again.returncode == 0, again.stderr
    assert report.read_text() == html


def test_preview_single_json_and_output_override(tmp_path: Path) -> None:
    beach = tmp_path / "beach.mp4"
    write_solid_video(path=beach, kind="stripes", frame_count=30, fps=10.0)
    project = tmp_path / "sunset.json"
    _project(path=project, shots=[_shot(video=beach, start=0.0, end=2.0)])
    result = run_cli(["preview", str(project), "--no-open"])
    assert result.returncode == 0, result.stderr
    default_report = tmp_path / "sunset-preview.html"
    assert default_report.is_file() is True
    custom = tmp_path / "out" / "gallery.html"
    custom.parent.mkdir()
    overridden = run_cli(["preview", str(project), "--output", str(custom), "--no-open"])
    assert overridden.returncode == 0, overridden.stderr
    assert custom.is_file() is True
    assert "sunset.xml" in custom.read_text()


def test_preview_empty_folder_and_missing_video(tmp_path: Path) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    missing = run_cli(["preview", str(empty), "--no-open"])
    assert missing.returncode == 0, missing.stderr
    assert "No mash-up JSON files found" in missing.stdout
    assert (empty / "preview.html").exists() is False
    gone = tmp_path / "gone.mp4"
    project = tmp_path / "city.json"
    _project(path=project, shots=[_shot(video=gone, start=0.0, end=2.0)])
    result = run_cli(["preview", str(project), "--no-open"])
    assert result.returncode == 0, result.stderr
    html = (tmp_path / "city-preview.html").read_text()
    assert "Video file not found" in html
    assert "gone.mp4" in html


def test_preview_caps_huge_mashup_at_twelve_clips(tmp_path: Path) -> None:
    beach = tmp_path / "beach.mp4"
    write_solid_video(path=beach, kind="checker", frame_count=40, fps=10.0)
    shots = []
    for index in range(13):
        start = float(index) * 0.2
        shots.append(_shot(video=beach, start=start, end=start + 0.2))
    project = tmp_path / "ocean.json"
    _project(path=project, shots=shots)
    result = run_cli(["preview", str(project), "--no-open"])
    assert result.returncode == 0, result.stderr
    html = (tmp_path / "ocean-preview.html").read_text()
    assert html.count("data:image/jpeg;base64,") == 12
    assert "13 clips" in html
    assert "showing 12" in html
