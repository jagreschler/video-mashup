from pathlib import Path

from song_xml_video_helpers import video_linked_song_xml
from video_mashup.queries.list_song_xml_tracks import ListSongXmlTracks


def test_list_song_xml_tracks_omits_video_linked_audio_track(tmp_path: Path) -> None:
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(video_linked_song_xml())
    lister = ListSongXmlTracks()
    tracks = lister.call(xml_path=str(xml_path))
    assert len(tracks) == 2
    assert tracks[0].number == 1
    assert tracks[0].clip_count == 2
    assert tracks[1].number == 2
    assert tracks[1].clip_count == 20

