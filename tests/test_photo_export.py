import xml.etree.ElementTree as ET
from pathlib import Path

from photo_plan_helpers import song_photo_library
from scan_helpers import run_cli
from video_mashup.queries.is_still_image import IsStillImage


def test_export_writes_image_clipitems_for_photo_cuts(tmp_path: Path) -> None:
    db_path, photos = song_photo_library(tmp_path=tmp_path, cuts=(2.0, 8.0, 11.0), duration=16.0)
    project = tmp_path / "mashup.json"
    planned = run_cli(
        [
            "plan", "--db", str(db_path), "--output", str(project), "--song", "beach-vibe",
            "--photo-folder", str(photos), "--no-refine", "--max-videos", "4",
        ],
    )
    assert planned.returncode == 0, planned.stderr
    xml_path = tmp_path / "mashup.xml"
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--fps", "30", "--db", str(db_path)])
    assert exported.returncode == 0, exported.stderr
    root = _root(xml_path)
    video_clips = root.findall("./sequence/media/video/track/clipitem")
    assert len(video_clips) == 4
    checker = IsStillImage()
    image_names = []
    for clip in video_clips:
        name = clip.find("name").text
        still = checker.call(path=name)
        if still is True:
            image_names.append(name)
            file_node = clip.find("file")
            assert file_node.find("duration").text == "0"
    assert len(image_names) == 2


def _root(path: Path) -> ET.Element:
    text = path.read_text()
    marker = text.find("<xmeml")
    return ET.fromstring(text[marker:])
