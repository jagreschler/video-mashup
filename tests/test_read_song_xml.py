from pathlib import Path

import pytest
from song_xml_video_helpers import video_linked_song_xml
from video_mashup.queries.read_song_xml import ReadSongXml


def test_reads_tracks_ntsc_sort_and_audio_path(tmp_path: Path) -> None:
    xml_path = tmp_path / "sunset.xml"
    audio = tmp_path / "sunset.mp3"
    audio.write_bytes(b"")
    xml_path.write_text(_xml(
        ntsc=True, track1=[(30, 60)], track2=[(0, 30), (60, 90)],
        track3=[(0, 90)], audio_url=_file_url(path=audio),
    ))
    reader = ReadSongXml()
    template = reader.call(xml_path=str(xml_path))
    fps = 30 * 1000 / 1001
    assert template.name == "sunset"
    assert template.audio_path == str(audio)
    assert template.duration_seconds == 90 / fps
    assert len(template.segments) == 3
    first = template.segments[0]
    second = template.segments[1]
    third = template.segments[2]
    assert first.speaking is False
    assert first.start_seconds == 0.0
    assert first.end_seconds == 30 / fps
    assert second.speaking is True
    assert second.start_seconds == 30 / fps
    assert third.speaking is False
    assert third.end_seconds == 90 / fps


def test_reads_non_ntsc_frames(tmp_path: Path) -> None:
    xml_path = tmp_path / "ocean.xml"
    xml_path.write_text(_xml(ntsc=False, track1=[], track2=[(0, 30)], track3=[], audio_url=None))
    reader = ReadSongXml()
    template = reader.call(xml_path=str(xml_path))
    assert template.audio_path is None
    assert template.segments[0].end_seconds == 1.0
    assert template.duration_seconds == 1.0


def test_reads_track_one_only_or_track_two_only(tmp_path: Path) -> None:
    reader = ReadSongXml()
    speaking_path = tmp_path / "sunset.xml"
    speaking_path.write_text(_xml(ntsc=False, track1=[(0, 15)], track2=[], track3=[], audio_url=None))
    speaking = reader.call(xml_path=str(speaking_path))
    assert len(speaking.segments) == 1
    assert speaking.segments[0].speaking is True
    cuts_path = tmp_path / "ocean.xml"
    cuts_path.write_text(_xml(ntsc=False, track1=[], track2=[(0, 15)], track3=[(0, 15)], audio_url=None))
    cuts = reader.call(xml_path=str(cuts_path))
    assert len(cuts.segments) == 1
    assert cuts.segments[0].speaking is False


def test_read_song_xml_ignores_video_linked_audio_clips(tmp_path: Path) -> None:
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(video_linked_song_xml())
    reader = ReadSongXml()
    template = reader.call(xml_path=str(xml_path), speaking_track=1, song_tracks=(1, 2, 3))
    assert len(template.segments) == 22
    assert template.ignored_video_clips == 4
    assert template.duration_seconds == 78.0
    last = template.segments[21]
    assert last.end_seconds == 78.0


def test_raises_when_sequence_or_clips_are_missing(tmp_path: Path) -> None:
    reader = ReadSongXml()
    missing = tmp_path / "empty.xml"
    missing.write_text("<xmeml version=\"5\"></xmeml>")
    with pytest.raises(ValueError, match="no sequence"):
        reader.call(xml_path=str(missing))
    bare = tmp_path / "bare.xml"
    bare.write_text(_xml(ntsc=False, track1=[(10, 10)], track2=[], track3=[(0, 30)], audio_url=None))
    with pytest.raises(ValueError, match="no valid clips"):
        reader.call(xml_path=str(bare))


def test_custom_speaking_track_and_no_speaking_track(tmp_path: Path) -> None:
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(_xml(
        ntsc=False, track1=[(0, 30)], track2=[(30, 60)], track3=[(60, 90)], audio_url=None,
    ))
    reader = ReadSongXml()
    chosen = reader.call(xml_path=str(xml_path), speaking_track=2, song_tracks=(1, 2))
    assert len(chosen.segments) == 2
    assert chosen.segments[0].speaking is False
    assert chosen.segments[1].speaking is True
    none = reader.call(xml_path=str(xml_path), speaking_track=None, song_tracks=(1, 2))
    assert len(none.segments) == 2
    assert none.segments[0].speaking is False
    assert none.segments[1].speaking is False
    assert none.duration_seconds == 2.0


def _file_url(*, path: Path) -> str:
    text = str(path)
    encoded = text.replace(" ", "%20")
    return f"file://localhost{encoded}"


def _xml(*, ntsc: bool, track1, track2, track3, audio_url: str | None) -> str:
    flag = "FALSE"
    if ntsc is True:
        flag = "TRUE"
    file_xml = ""
    if audio_url is not None:
        file_xml = f"<file><pathurl>{audio_url}</pathurl></file>"
    return (
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        f"<ntsc>{flag}</ntsc></rate><media><audio>"
        f"{_track(clips=track1, file_xml=file_xml)}"
        f"{_track(clips=track2, file_xml=file_xml)}"
        f"{_track(clips=track3, file_xml='')}"
        "</audio></media></sequence></xmeml>"
    )


def _track(*, clips, file_xml: str) -> str:
    items = []
    for start, end in clips:
        items.append(f"<clipitem><start>{start}</start><end>{end}</end>{file_xml}</clipitem>")
    body = "".join(items)
    return f"<track>{body}</track>"

