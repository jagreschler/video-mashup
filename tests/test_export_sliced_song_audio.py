import json
import xml.etree.ElementTree as ET
from pathlib import Path

from scan_helpers import run_cli
from video_builders import write_solid_video
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_export_slices_quiet_and_song_cuts_onto_separate_tracks(tmp_path: Path) -> None:
    db_path, video, audio = _save_song_with_template(folder=tmp_path, cuts=_quiet_and_song_cuts())
    output = _export_song_mashup(folder=tmp_path, video=video, db_path=db_path, out_seconds=3.0)
    root = _root(path=output)
    tracks = root.findall("./sequence/media/audio/track")
    assert len(tracks) == 3
    quiet_clips = tracks[1].findall("clipitem")
    song_clips = tracks[2].findall("clipitem")
    assert len(quiet_clips) == 1
    _assert_clip(clip=quiet_clips[0], start="0", end="30")
    assert len(song_clips) == 2
    _assert_clip(clip=song_clips[0], start="30", end="60")
    _assert_clip(clip=song_clips[1], start="60", end="90")
    text = output.read_text()
    assert text.count('<file id="audio-file-1">') == 1
    assert audio.name in text


def test_export_slices_song_cuts_when_template_has_no_quiet(tmp_path: Path) -> None:
    db_path, video, _audio = _save_song_with_template(folder=tmp_path, cuts=_song_only_cuts())
    output = _export_song_mashup(folder=tmp_path, video=video, db_path=db_path, out_seconds=3.0)
    root = _root(path=output)
    tracks = root.findall("./sequence/media/audio/track")
    assert len(tracks) == 2
    song_clips = tracks[1].findall("clipitem")
    assert len(song_clips) == 3
    _assert_clip(clip=song_clips[0], start="0", end="30")
    _assert_clip(clip=song_clips[1], start="30", end="60")
    _assert_clip(clip=song_clips[2], start="60", end="90")


def test_export_sliced_audio_stops_at_song_portion(tmp_path: Path) -> None:
    db_path, video, _audio = _save_song_with_template(folder=tmp_path, cuts=_quiet_and_song_cuts())
    output = _export_song_mashup(folder=tmp_path, video=video, db_path=db_path, out_seconds=1.5)
    root = _root(path=output)
    tracks = root.findall("./sequence/media/audio/track")
    quiet_clips = tracks[1].findall("clipitem")
    song_clips = tracks[2].findall("clipitem")
    assert len(quiet_clips) == 1
    _assert_clip(clip=quiet_clips[0], start="0", end="30")
    assert len(song_clips) == 1
    _assert_clip(clip=song_clips[0], start="30", end="45")
    for clip in quiet_clips + song_clips:
        assert int(clip.find("end").text) <= 45
        assert int(clip.find("out").text) <= 45


def test_export_audio_flag_on_songless_mashup_keeps_uncut_clip(tmp_path: Path) -> None:
    video = tmp_path / "clip_a.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    audio = tmp_path / "sunset.mp3"
    audio.write_bytes(b"audio")
    project = tmp_path / "mashup.json"
    output = tmp_path / "mashup.xml"
    _project(path=project, video=video, song_name=None, out_seconds=2.0)
    result = run_cli([
        "export", str(project), "--output", str(output), "--audio", str(audio), "--fps", "30",
    ])
    assert result.returncode == 0, result.stderr
    root = _root(path=output)
    tracks = root.findall("./sequence/media/audio/track")
    assert len(tracks) == 2
    song_clips = tracks[1].findall("clipitem")
    assert len(song_clips) == 1
    assert song_clips[0].attrib["id"] == "audio-clip-1"
    assert song_clips[0].find("start").text == "0"
    assert song_clips[0].find("end").text == "60"


def _save_song_with_template(
    *, folder: Path, cuts: tuple[SongSegment, ...],
) -> tuple[Path, Path, Path]:
    video = folder / "clip_a.mp4"
    write_solid_video(path=video, kind="checker", frame_count=40, fps=10.0)
    audio = folder / "sunset.mp3"
    audio.write_bytes(b"audio")
    db_path = folder / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="sunset", source_path=str(video), audio_path=str(audio), duration_seconds=3.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00", artist="ocean",
    )
    library.save(song=song)
    song_id = library.find_id(name="sunset")
    store = SongTemplateStore(path=str(db_path))
    store.save(
        song_id=song_id, name="sunset", source_path="sunset.xml", duration_seconds=3.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    return db_path, video, audio


def _export_song_mashup(*, folder: Path, video: Path, db_path: Path, out_seconds: float) -> Path:
    project = folder / "mashup.json"
    output = folder / "mashup.xml"
    _project(path=project, video=video, song_name="sunset", out_seconds=out_seconds)
    result = run_cli([
        "export", str(project), "--output", str(output), "--db", str(db_path), "--fps", "30",
    ])
    assert result.returncode == 0, result.stderr
    return output


def _project(*, path: Path, video: Path, song_name: str | None, out_seconds: float) -> None:
    payload = {
        "version": 1,
        "shots": [{"video_path": str(video), "in_seconds": 0.0, "out_seconds": out_seconds}],
    }
    if song_name is not None:
        payload["song_name"] = song_name
    path.write_text(json.dumps(payload, indent=2) + "\n")

def _quiet_and_song_cuts() -> tuple[SongSegment, ...]:
    return (
        SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=True),
        SongSegment(start_seconds=1.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=3.0, speaking=False),
    )

def _song_only_cuts() -> tuple[SongSegment, ...]:
    return (
        SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=False),
        SongSegment(start_seconds=1.0, end_seconds=2.0, speaking=False),
        SongSegment(start_seconds=2.0, end_seconds=3.0, speaking=False),
    )

def _assert_clip(*, clip: ET.Element, start: str, end: str) -> None:
    assert clip.find("start").text == start
    assert clip.find("end").text == end
    assert clip.find("in").text == start
    assert clip.find("out").text == end

def _root(*, path: Path) -> ET.Element:
    text = path.read_text()
    marker = text.find("<xmeml")
    return ET.fromstring(text[marker:])
