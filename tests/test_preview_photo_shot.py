import json
from pathlib import Path

from photo_plan_helpers import write_image
from scan_helpers import run_cli
from video_builders import write_solid_video


def test_preview_writes_gallery_for_a_plan_with_a_photo_shot(tmp_path: Path) -> None:
    video = tmp_path / "clip_a.mp4"
    photo = tmp_path / "beach.jpg"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    write_image(path=photo, width=80, height=60)
    project = tmp_path / "mashup.json"
    payload = {
        "version": 1,
        "shots": [
            {"video_path": str(photo), "in_seconds": 0.0, "out_seconds": 2.0},
            {"video_path": str(video), "in_seconds": 0.0, "out_seconds": 3.0},
        ],
    }
    project.write_text(json.dumps(payload, indent=2) + "\n")
    result = run_cli(["preview", str(project), "--no-open"])
    assert result.returncode == 0, result.stderr
    report = tmp_path / "mashup-preview.html"
    assert report.is_file() is True
    html = report.read_text()
    assert "beach.jpg" in html
    assert "clip_a.mp4" in html
