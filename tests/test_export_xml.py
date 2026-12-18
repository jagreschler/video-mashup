import json
import xml.etree.ElementTree as ET
from pathlib import Path

from scan_helpers import run_cli
from video_builders import write_solid_video


def _write_project(*, path: Path, shots: list[dict]) -> None:
    payload = {"version": 1, "shots": shots}
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _export(project: Path, output: Path) -> None:
    result = run_cli(["export", str(project), "--output", str(output), "--fps", "30"])
    assert result.returncode == 0, result.stderr


def _root(path: Path) -> ET.Element:
    text = path.read_text()
    marker = text.find("<xmeml")
    return ET.fromstring(text[marker:])


def test_export_xml_has_linked_video_and_audio_tracks(tmp_path: Path) -> None:
    video = tmp_path / "left.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _write_project(
        path=project,
        shots=[
            {
                "video_path": str(video),
                "in_seconds": 0.0,
                "out_seconds": 2.0,
                "duration_seconds": 99.0,
            },
            {
                "video_path": str(video),
                "in_seconds": 2.0,
                "out_seconds": 3.5,
                "duration_seconds": 1.0,
            },
        ],
    )
    _export(project, output)
    text = output.read_text()
    assert text.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n')
    root = _root(output)
    assert root.tag == "xmeml"
    assert root.attrib["version"] == "4"
    video_clips = root.findall("./sequence/media/video/track/clipitem")
    audio_clips = root.findall("./sequence/media/audio/track/clipitem")
    assert len(video_clips) == 2
    assert len(audio_clips) == 2
    assert video_clips[0].attrib["id"] == "clipitem-1"
    assert audio_clips[0].attrib["id"] == "clipitem-audio-1"
    links = [node.text for node in video_clips[0].findall("./link/linkclipref")]
    assert "clipitem-1" in links
    assert "clipitem-audio-1" in links


def test_export_places_clips_back_to_back_and_ignores_stale_duration(tmp_path: Path) -> None:
    video = tmp_path / "left.mp4"
    write_solid_video(path=video, kind="circle", frame_count=50, fps=10.0)
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _write_project(
        path=project,
        shots=[
            {
                "video_path": str(video),
                "in_seconds": 0.0,
                "out_seconds": 2.0,
                "duration_seconds": 99.0,
            },
            {
                "video_path": str(video),
                "in_seconds": 1.0,
                "out_seconds": 2.5,
                "duration_seconds": 50.0,
            },
        ],
    )
    _export(project, output)
    root = _root(output)
    clips = root.findall("./sequence/media/video/track/clipitem")
    first_end = int(clips[0].find("end").text)
    second_start = int(clips[1].find("start").text)
    second_end = int(clips[1].find("end").text)
    assert int(clips[0].find("start").text) == 0
    assert first_end == 60
    assert second_start == first_end
    assert second_end == 105
    assert int(root.find("./sequence/duration").text) == second_end
    assert int(clips[0].find("in").text) == 0
    assert int(clips[0].find("out").text) == 60


def test_export_reuses_file_id_and_encodes_pathurl(tmp_path: Path) -> None:
    video = tmp_path / "my clip & one.mp4"
    write_solid_video(path=video, kind="stripes", frame_count=40, fps=10.0)
    project = tmp_path / "mashup.json"
    output = tmp_path / "out" / "mashup.xml"
    _write_project(
        path=project,
        shots=[
            {"video_path": str(video), "in_seconds": 0.0, "out_seconds": 1.0},
            {"video_path": str(video), "in_seconds": 1.0, "out_seconds": 2.0},
        ],
    )
    _export(project, output)
    text = output.read_text()
    assert text.count('<file id="file-1">') == 1
    assert text.count('<file id="file-1"/>') >= 1
    assert "%20" in text
    assert "%26" in text
    root = _root(output)
    files = root.findall("./sequence/media/video/track/clipitem/file")
    assert files[0].attrib["id"] == "file-1"
    assert files[0].find("pathurl") is not None
    assert files[1].attrib["id"] == "file-1"
    assert files[1].find("pathurl") is None
