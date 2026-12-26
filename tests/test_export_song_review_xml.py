import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from export_song_review_helpers import FakeSongReviewProbe, quiet_cuts, save_review_song, song_cuts
from scan_helpers import run_cli
from video_mashup.commands.export_song_review_xml import ExportSongReviewXml
from video_mashup.queries.read_song_xml import ReadSongXml
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts


def test_export_review_xml_round_trips_song_cuts(tmp_path: Path) -> None:
    db_path, video = save_review_song(folder=tmp_path, audio_path=None, cuts=song_cuts())
    output = tmp_path / "sunset_review.xml"
    exporter = ExportSongReviewXml()
    result = exporter.call(
        song_name="sunset", output_path=str(output), db_path=str(db_path), metadata_probe=FakeSongReviewProbe(),
    )
    assert result.shot_count == 3
    text = output.read_text()
    assert text.startswith('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n')
    root = _root(path=output)
    assert root.attrib["version"] == "4"
    video_clips = root.findall("./sequence/media/video/track/clipitem")
    audio_tracks = root.findall("./sequence/media/audio/track")
    assert len(video_clips) == 1
    assert video_clips[0].find("start").text == "0"
    assert video_clips[0].find("end").text == "90"
    assert str(video.name) in video_clips[0].find("name").text
    assert len(audio_tracks) == 1
    audio_clips = audio_tracks[0].findall("clipitem")
    assert len(audio_clips) == 3
    assert audio_clips[0].findall("link") == []
    reader = ReadSongXml()
    template = reader.call(xml_path=str(output), speaking_track=None, song_tracks=(1,))
    assert template.ignored_video_clips == 1
    assert len(template.segments) == 3
    assert template.segments[0].start_seconds == 0.0
    assert template.segments[2].end_seconds == 3.0


def test_export_review_puts_quiet_cuts_on_audio_track_one(tmp_path: Path) -> None:
    db_path, _video = save_review_song(folder=tmp_path, audio_path=None, cuts=quiet_cuts())
    output = tmp_path / "sunset_review.xml"
    exporter = ExportSongReviewXml()
    exporter.call(
        song_name="sunset", output_path=str(output), db_path=str(db_path), metadata_probe=FakeSongReviewProbe(),
    )
    root = _root(path=output)
    tracks = root.findall("./sequence/media/audio/track")
    assert len(tracks) == 2
    quiet_clips = tracks[0].findall("clipitem")
    song_clips = tracks[1].findall("clipitem")
    assert len(quiet_clips) == 1
    assert quiet_clips[0].find("end").text == "30"
    assert len(song_clips) == 1
    assert song_clips[0].find("start").text == "30"
    reader = ReadSongXml()
    template = reader.call(xml_path=str(output), speaking_track=1, song_tracks=(2,))
    assert template.segments[0].speaking is True
    assert template.segments[1].speaking is False


def test_export_review_prefers_linked_audio_then_source_video(tmp_path: Path) -> None:
    audio = tmp_path / "sunset.mp3"
    audio.write_bytes(b"audio")
    db_path, video = save_review_song(folder=tmp_path, audio_path=str(audio), cuts=song_cuts())
    output = tmp_path / "sunset_review.xml"
    exporter = ExportSongReviewXml()
    exporter.call(
        song_name="sunset", output_path=str(output), db_path=str(db_path), metadata_probe=FakeSongReviewProbe(),
    )
    linked = _root(path=output)
    linked_url = linked.find("./sequence/media/audio/track/clipitem/file/pathurl").text
    assert "sunset.mp3" in linked_url
    fallback_db, fallback_video = save_review_song(
        folder=tmp_path / "fallback", audio_path=None, cuts=song_cuts(),
    )
    fallback_out = tmp_path / "fallback_review.xml"
    exporter.call(
        song_name="sunset", output_path=str(fallback_out), db_path=str(fallback_db),
        metadata_probe=FakeSongReviewProbe(),
    )
    fallback = _root(path=fallback_out)
    fallback_url = fallback.find("./sequence/media/audio/track/clipitem/file/pathurl").text
    assert fallback_video.name in fallback_url
    assert video.name == "clip_a.mp4"


def test_export_review_raises_when_song_source_or_cuts_are_missing(tmp_path: Path) -> None:
    exporter = ExportSongReviewXml()
    db_path = tmp_path / "fingerprints.sqlite3"
    output = tmp_path / "sunset_review.xml"
    with pytest.raises(ValueError, match="Song not found"):
        exporter.call(song_name="sunset", output_path=str(output), db_path=str(db_path))
    library = SongLibrary(path=str(db_path))
    empty = SongCuts(
        name="sunset", source_path="", audio_path=None, duration_seconds=3.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=empty)
    with pytest.raises(ValueError, match="no source video"):
        exporter.call(song_name="sunset", output_path=str(output), db_path=str(db_path))
    missing = SongCuts(
        name="sunset", source_path=str(tmp_path / "missing.mp4"), audio_path=None, duration_seconds=3.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=missing)
    with pytest.raises(ValueError, match="Source video not found"):
        exporter.call(song_name="sunset", output_path=str(output), db_path=str(db_path))
    video = tmp_path / "clip_a.mp4"
    video.write_bytes(b"video")
    bare = SongCuts(
        name="sunset", source_path=str(video), audio_path=None, duration_seconds=3.0,
        cuts=(), created_at="2026-01-01T00:00:00+00:00",
    )
    library.save(song=bare)
    with pytest.raises(ValueError, match="no saved cuts"):
        exporter.call(
            song_name="sunset", output_path=str(output), db_path=str(db_path), metadata_probe=FakeSongReviewProbe(),
        )


def test_export_review_cli_writes_xml(tmp_path: Path) -> None:
    db_path, _video = save_review_song(folder=tmp_path, audio_path=None, cuts=song_cuts())
    output = tmp_path / "sunset_review.xml"
    result = run_cli([
        "export-review", "sunset", "--output", str(output), "--db", str(db_path), "--fps", "30",
    ])
    assert result.returncode == 0, result.stderr
    assert output.is_file() is True
    assert "sunset" in result.stdout
    assert "3" in result.stdout
    assert str(output) in result.stdout


def _root(*, path: Path) -> ET.Element:
    text = path.read_text()
    marker = text.find("<xmeml")
    return ET.fromstring(text[marker:])
