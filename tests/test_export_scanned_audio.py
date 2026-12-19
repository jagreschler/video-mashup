import json
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from scan_helpers import run_cli
from video_builders import write_solid_video
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _project(*, path: Path, video: Path, song_name: str) -> None:
    payload = {
        "version": 1,
        "song_name": song_name,
        "shots": [{"video_path": str(video), "in_seconds": 0.0, "out_seconds": 2.0}],
    }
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


def test_export_picks_scanned_mp3_unless_audio_flag_overrides(tmp_path: Path) -> None:
    video = tmp_path / "beach.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    source = tmp_path / "hike.mp4"
    source.write_bytes(b"song")
    music = tmp_path / "music"
    music.mkdir()
    scanned = music / "artist-sunset-drive.mp3"
    scanned.write_bytes(b"ID3")
    override = tmp_path / "city.wav"
    override.write_bytes(b"RIFF")
    db_path = tmp_path / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="2020-05-01-artist-sunset-drive-v1", source_path=str(source), audio_path=None,
            duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    scanned_run = run_cli(["scan-audio", str(music), "--db", str(db_path)])
    assert scanned_run.returncode == 0, scanned_run.stderr
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _project(path=project, video=video, song_name="2020-05-01-artist-sunset-drive-v1")
    exported = run_cli(["export", str(project), "--output", str(output), "--db", str(db_path), "--fps", "30"])
    assert exported.returncode == 0, exported.stderr
    clip = _song_clip(output)
    assert clip is not None
    encoded = quote(str(scanned.resolve()), safe="/:")
    assert clip.find("./file/pathurl").text == f"file://localhost{encoded}"
    overridden = run_cli(
        ["export", str(project), "--output", str(output), "--db", str(db_path), "--audio", str(override), "--fps", "30"],
    )
    assert overridden.returncode == 0, overridden.stderr
    override_clip = _song_clip(output)
    assert override_clip is not None
    override_encoded = quote(str(override.resolve()), safe="/:")
    assert override_clip.find("./file/pathurl").text == f"file://localhost{override_encoded}"
