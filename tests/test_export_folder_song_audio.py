import json
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from scan_helpers import run_cli
from video_builders import write_solid_video


def _project(*, path: Path, video: Path, song_name: str | None = None) -> None:
    payload = {
        "version": 1,
        "shots": [{"video_path": str(video), "in_seconds": 0.0, "out_seconds": 2.0}],
    }
    if song_name is not None:
        payload["song_name"] = song_name
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _song_clip(path: Path):
    text = path.read_text()
    marker = text.find("<xmeml")
    root = ET.fromstring(text[marker:])
    clips = root.findall("./sequence/media/audio/track/clipitem")
    for clip in clips:
        if clip.attrib.get("id") == "audio-clip-1":
            return clip
    return None


def test_export_folder_audio_and_missing_song_errors(tmp_path: Path) -> None:
    video = tmp_path / "beach.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    audio = tmp_path / "sunset.wav"
    audio.write_bytes(b"RIFF")
    folder = tmp_path / "mashups"
    folder.mkdir()
    _project(path=folder / "city.json", video=video)
    result = run_cli(["export", str(folder), "--audio", str(audio), "--fps", "30"])
    assert result.returncode == 0, result.stderr
    clip = _song_clip(folder / "city.xml")
    assert clip is not None
    encoded = quote(str(audio.resolve()), safe="/:")
    assert clip.find("./file/pathurl").text == f"file://localhost{encoded}"
    missing = run_cli(["export", str(folder), "--audio", str(tmp_path / "hike.wav")])
    assert missing.returncode == 1
    assert "hike.wav" in missing.stderr
    assert "Traceback" not in missing.stderr
    _project(path=folder / "city.json", video=video, song_name="beach-vibe")
    db_path = tmp_path / "fingerprints.sqlite3"
    absent = run_cli(["export", str(folder), "--db", str(db_path), "--fps", "30"])
    assert absent.returncode == 1
    assert "beach-vibe" in absent.stderr
    assert "Traceback" not in absent.stderr
