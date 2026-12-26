import xml.etree.ElementTree as ET
from pathlib import Path

from export_song_review_helpers import FakeSongReviewProbe, save_review_song
from video_mashup.commands.export_song_review_xml import ExportSongReviewXml
from video_mashup.queries.read_song_xml import ReadSongXml
from video_mashup.value_objects.song_segment import SongSegment


def test_export_review_all_quiet_template_omits_empty_song_track(tmp_path: Path) -> None:
    cuts = (
        SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=True),
        SongSegment(start_seconds=1.0, end_seconds=3.0, speaking=True),
    )
    db_path, _video = save_review_song(folder=tmp_path, audio_path=None, cuts=cuts)
    output = tmp_path / "sunset_review.xml"
    exporter = ExportSongReviewXml()
    exporter.call(
        song_name="sunset", output_path=str(output), db_path=str(db_path), metadata_probe=FakeSongReviewProbe(),
    )
    text = output.read_text()
    marker = text.find("<xmeml")
    root = ET.fromstring(text[marker:])
    tracks = root.findall("./sequence/media/audio/track")
    assert len(tracks) == 1
    quiet_clips = tracks[0].findall("clipitem")
    assert len(quiet_clips) == 2
    reader = ReadSongXml()
    template = reader.call(xml_path=str(output), speaking_track=1, song_tracks=(1,))
    assert len(template.segments) == 2
    assert template.segments[0].speaking is True
    assert template.segments[1].speaking is True
