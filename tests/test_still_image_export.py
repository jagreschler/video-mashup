import json
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np

from scan_helpers import run_cli
from video_builders import write_solid_video


def test_export_writes_still_image_clip_without_audio_and_keeps_later_video_times(tmp_path: Path) -> None:
    video = tmp_path / "sunset.mp4"
    later = tmp_path / "hike.mp4"
    image = tmp_path / "beach.jpg"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0, width=64, height=48)
    write_solid_video(path=later, kind="stripes", frame_count=40, fps=10.0, width=64, height=48)
    _write_image(path=image, width=80, height=60)
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _write_project(
        path=project,
        shots=[
            {"video_path": str(video), "in_seconds": 0.0, "out_seconds": 2.0},
            {"video_path": str(image), "in_seconds": 0.0, "out_seconds": 1.0},
            {"video_path": str(later), "in_seconds": 0.0, "out_seconds": 1.5},
        ],
    )
    result = run_cli(["export", str(project), "--output", str(output), "--fps", "30"])
    assert result.returncode == 0, result.stderr
    root = _root(output)
    video_clips = root.findall("./sequence/media/video/track/clipitem")
    audio_clips = root.findall("./sequence/media/audio/track/clipitem")
    assert len(video_clips) == 3
    image_clip = video_clips[1]
    assert image_clip.find("name").text == "beach.jpg"
    assert int(image_clip.find("start").text) == 60
    assert int(image_clip.find("end").text) == 90
    assert int(image_clip.find("duration").text) == 2592000
    assert int(image_clip.find("in").text) == 108000
    assert int(image_clip.find("out").text) == 108030
    image_file = image_clip.find("file")
    assert image_file.find("duration").text == "0"
    assert image_file.find("./media/video/samplecharacteristics/width").text == "80"
    assert image_file.find("./media/video/samplecharacteristics/height").text == "60"
    assert image_file.find("./media/audio") is None
    audio_names = []
    for clip in audio_clips:
        audio_names.append(clip.find("name").text)
    assert "beach.jpg" not in audio_names
    assert len(audio_clips) == 2
    later_clip = video_clips[2]
    assert later_clip.find("name").text == "hike.mp4"
    assert int(later_clip.find("start").text) == 90
    assert int(later_clip.find("end").text) == 135
    later_file_id = later_clip.find("file").attrib["id"]
    later_audio = audio_clips[1]
    assert later_audio.find("name").text == "hike.mp4"
    assert later_audio.find("file").attrib["id"] == later_file_id
    assert int(root.find("./sequence/duration").text) == 135


def _write_image(*, path: Path, width: int, height: int) -> None:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = (0, 180, 255)
    written = cv2.imwrite(str(path), frame)
    assert written is True


def _write_project(*, path: Path, shots: list[dict]) -> None:
    payload = {"version": 1, "shots": shots}
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _root(path: Path) -> ET.Element:
    text = path.read_text()
    marker = text.find("<xmeml")
    return ET.fromstring(text[marker:])
