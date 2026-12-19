import json
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

from scan_helpers import run_cli
from video_builders import write_solid_video
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _project(*, path: Path, video: Path, song_name: str | None = None) -> None:
    payload = {
        "version": 1,
        "shots": [{"video_path": str(video), "in_seconds": 0.0, "out_seconds": 2.0}],
    }
    if song_name is not None:
        payload["song_name"] = song_name
    path.write_text(json.dumps(payload, indent=2) + "\n")


def _root(path: Path) -> ET.Element:
    text = path.read_text()
    marker = text.find("<xmeml")
    return ET.fromstring(text[marker:])


def _song_clip(root: ET.Element):
    clips = root.findall("./sequence/media/audio/track/clipitem")
    for clip in clips:
        if clip.attrib.get("id") == "audio-clip-1":
            return clip
    return None


def _save_song(*, db_path: Path, name: str, source_path: str, audio_path: str | None) -> None:
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name=name, source_path=source_path, audio_path=audio_path, duration_seconds=6.0,
            cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )


def test_export_song_name_uses_saved_audio_or_source_path(tmp_path: Path) -> None:
    video = tmp_path / "beach.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    audio = tmp_path / "sunset.wav"
    audio.write_bytes(b"RIFF")
    source = tmp_path / "hike.mp4"
    source.write_bytes(b"song")
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="beach-vibe", source_path=str(source), audio_path=str(audio))
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _project(path=project, video=video, song_name="beach-vibe")
    result = run_cli(["export", str(project), "--output", str(output), "--db", str(db_path), "--fps", "30"])
    assert result.returncode == 0, result.stderr
    root = _root(output)
    clip = _song_clip(root)
    assert clip is not None
    total = root.find("./sequence/duration").text
    assert clip.find("start").text == "0"
    assert clip.find("end").text == total
    assert clip.find("in").text == "0"
    assert clip.find("out").text == total
    pathurl = clip.find("./file/pathurl").text
    encoded = quote(str(audio.resolve()), safe="/:")
    assert pathurl == f"file://localhost{encoded}"
    assert clip.find("./file/media/audio/channelcount").text == "2"
    assert clip.find("./file/media/audio/samplecharacteristics/depth").text == "16"
    assert clip.find("./file/media/audio/samplecharacteristics/samplerate").text == "48000"
    assert clip.find("./sourcetrack/mediatype").text == "audio"
    assert clip.find("./sourcetrack/trackindex").text == "1"
    assert clip.find("./file/rate/timebase").text == root.find("./sequence/rate/timebase").text
    assert clip.find("./file/rate/ntsc").text == root.find("./sequence/rate/ntsc").text
    _save_song(db_path=db_path, name="city-lights", source_path=str(source), audio_path=None)
    plain = tmp_path / "city.json"
    city_xml = tmp_path / "city.xml"
    _project(path=plain, video=video, song_name="city-lights")
    second = run_cli(["export", str(plain), "--output", str(city_xml), "--db", str(db_path), "--fps", "30"])
    assert second.returncode == 0, second.stderr
    city_clip = _song_clip(_root(city_xml))
    assert city_clip is not None
    source_url = city_clip.find("./file/pathurl").text
    source_encoded = quote(str(source.resolve()), safe="/:")
    assert source_url == f"file://localhost{source_encoded}"


def test_export_audio_flag_overrides_song_and_works_without_song(tmp_path: Path) -> None:
    video = tmp_path / "beach.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    saved = tmp_path / "sunset.wav"
    override = tmp_path / "city.wav"
    saved.write_bytes(b"RIFF")
    override.write_bytes(b"RIFF")
    db_path = tmp_path / "fingerprints.sqlite3"
    _save_song(db_path=db_path, name="beach-vibe", source_path=str(video), audio_path=str(saved))
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _project(path=project, video=video, song_name="beach-vibe")
    result = run_cli(
        ["export", str(project), "--output", str(output), "--db", str(db_path), "--audio", str(override), "--fps", "30"],
    )
    assert result.returncode == 0, result.stderr
    clip = _song_clip(_root(output))
    assert clip is not None
    encoded = quote(str(override.resolve()), safe="/:")
    assert clip.find("./file/pathurl").text == f"file://localhost{encoded}"
    plain = tmp_path / "plain.json"
    plain_xml = tmp_path / "plain.xml"
    _project(path=plain, video=video)
    plain_result = run_cli(
        ["export", str(plain), "--output", str(plain_xml), "--audio", str(override), "--fps", "30"],
    )
    assert plain_result.returncode == 0, plain_result.stderr
    assert _song_clip(_root(plain_xml)) is not None


def test_export_plain_mashup_has_no_song_audio_clip(tmp_path: Path) -> None:
    video = tmp_path / "beach.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _project(path=project, video=video)
    result = run_cli(["export", str(project), "--output", str(output), "--fps", "30"])
    assert result.returncode == 0, result.stderr
    assert _song_clip(_root(output)) is None
    missing = run_cli(["export", str(project), "--output", str(output), "--audio", str(tmp_path / "missing.wav")])
    assert missing.returncode == 1
    assert "missing.wav" in missing.stderr
    unknown = tmp_path / "unknown.json"
    _project(path=unknown, video=video, song_name="beach-vibe")
    db_path = tmp_path / "fingerprints.sqlite3"
    absent = run_cli(["export", str(unknown), "--output", str(output), "--db", str(db_path), "--fps", "30"])
    assert absent.returncode == 1
    assert "beach-vibe" in absent.stderr
