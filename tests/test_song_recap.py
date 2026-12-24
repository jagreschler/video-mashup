import json
import xml.etree.ElementTree as ET
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def _library(*, tmp_path: Path) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("beach.mp4", "sunset.mp4", "hike.mp4", "ocean.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=80, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    library = SongLibrary(path=str(db_path))
    library.save(
        song=SongCuts(
            name="beach-vibe", source_path=str(videos / "beach.mp4"), audio_path=None,
            duration_seconds=6.0, cuts=(2.0, 4.0), created_at="2026-01-01T00:00:00+00:00",
        )
    )
    audio = tmp_path / "beach-vibe.wav"
    audio.write_bytes(b"RIFF")
    return db_path


def _plan(*, db_path: Path, output: Path, extra: list[str]):
    command = ["plan", "--db", str(db_path), "--output", str(output), "--song", "beach-vibe", "--no-refine", "--max-videos", "4"]
    command.extend(extra)
    result = run_cli(command)
    assert result.returncode == 0, result.stderr
    return json.loads(output.read_text()), result


def _inside_song(*, clip: dict, song_shots: list[dict]) -> bool:
    for shot in song_shots:
        same_video = clip["video_path"] == shot["video_path"]
        starts_inside = clip["in_seconds"] + 0.0005 >= shot["in_seconds"]
        ends_inside = clip["out_seconds"] <= shot["out_seconds"] + 0.0005
        if same_video is True and starts_inside is True and ends_inside is True:
            return True
    return False


def test_recap_reuses_song_footage_and_keeps_the_song_part(tmp_path: Path) -> None:
    plain_db = _library(tmp_path=tmp_path / "plain")
    recap_db = _library(tmp_path=tmp_path / "recap")
    plain, _plain_result = _plan(db_path=plain_db, output=tmp_path / "plain.json", extra=[])
    recap, recap_result = _plan(db_path=recap_db, output=tmp_path / "recap.json", extra=["--recap-length", "3"])
    song_count = len(plain["shots"])
    for index, shot in enumerate(plain["shots"]):
        recap_shot = recap["shots"][index]
        assert Path(recap_shot["video_path"]).name == Path(shot["video_path"]).name
        assert recap_shot["in_seconds"] == shot["in_seconds"]
        assert recap_shot["out_seconds"] == shot["out_seconds"]
        assert recap_shot["duration_seconds"] == shot["duration_seconds"]
    recap_shots = recap["shots"][song_count:]
    assert len(recap_shots) > 0
    recap_total = 0.0
    for clip in recap_shots:
        assert _inside_song(clip=clip, song_shots=recap["shots"][:song_count]) is True
        recap_total = recap_total + clip["duration_seconds"]
    assert recap_total <= 3.0005
    assert recap["total_duration_seconds"] == round(plain["total_duration_seconds"] + recap_total, 3)
    assert f"{recap['total_duration_seconds']:.3f} seconds" in recap_result.stdout
    again_db = _library(tmp_path=tmp_path / "again")
    again, _again_result = _plan(db_path=again_db, output=tmp_path / "again.json", extra=["--recap-length", "3"])
    again_recap = again["shots"][song_count:]
    assert len(again_recap) == len(recap_shots)
    for index, clip in enumerate(recap_shots):
        other = again_recap[index]
        assert Path(other["video_path"]).name == Path(clip["video_path"]).name
        assert other["in_seconds"] == clip["in_seconds"]
        assert other["out_seconds"] == clip["out_seconds"]


def test_recap_clips_do_not_repeat_and_prefer_another_video(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    plan, _result = _plan(db_path=db_path, output=tmp_path / "recap.json", extra=["--recap-length", "3"])
    song_shots = []
    recap_shots = []
    for shot in plan["shots"]:
        if shot.get("recap") is True:
            recap_shots.append(shot)
        else:
            song_shots.append(shot)
    assert len(recap_shots) > 1
    for index, clip in enumerate(recap_shots):
        for other in recap_shots[index + 1 :]:
            same_video = clip["video_path"] == other["video_path"]
            overlaps = clip["in_seconds"] < other["out_seconds"] and other["in_seconds"] < clip["out_seconds"]
            assert same_video is False or overlaps is False
        if index > 0:
            previous = recap_shots[index - 1]
            song_videos = set()
            for shot in song_shots:
                song_videos.add(shot["video_path"])
            if len(song_videos) > 1:
                assert clip["video_path"] != previous["video_path"]


def test_export_song_audio_ends_when_the_song_ends(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    project = tmp_path / "recap.json"
    plan, _result = _plan(db_path=db_path, output=project, extra=["--recap-length", "3"])
    xml_path = tmp_path / "recap.xml"
    audio = tmp_path / "beach-vibe.wav"
    exported = run_cli(["export", str(project), "--output", str(xml_path), "--audio", str(audio), "--fps", "30"])
    assert exported.returncode == 0, exported.stderr
    text = xml_path.read_text()
    root = ET.fromstring(text[text.find("<xmeml") :])
    song_seconds = 0.0
    for shot in plan["shots"]:
        if shot.get("recap") is True:
            break
        song_seconds = song_seconds + shot["duration_seconds"]
    song_frames = str(int(round(song_seconds * 30)))
    video_frames = root.find("./sequence/duration").text
    audio_clip = None
    for clip in root.findall("./sequence/media/audio/track/clipitem"):
        if clip.attrib.get("id") == "audio-clip-1":
            audio_clip = clip
    assert audio_clip is not None
    assert audio_clip.find("end").text == song_frames
    assert audio_clip.find("out").text == song_frames
    assert int(video_frames) > int(song_frames)
    preview = run_cli(["preview", str(project), "--output", str(tmp_path / "preview.html"), "--no-open"])
    assert preview.returncode == 0, preview.stderr


def test_recap_length_without_a_song_is_refused(tmp_path: Path) -> None:
    db_path = _library(tmp_path=tmp_path)
    missing_song = run_cli(
        ["plan", "--db", str(db_path), "--output", str(tmp_path / "plain.json"), "--recap-length", "3"],
    )
    assert missing_song.returncode == 1
    assert "--recap-length" in missing_song.stderr
    assert "--song" in missing_song.stderr
    zero = run_cli(
        ["plan", "--db", str(db_path), "--output", str(tmp_path / "zero.json"), "--song", "beach-vibe", "--recap-length", "0"],
    )
    assert zero.returncode == 1
    assert "--recap-length" in zero.stderr
