import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from import_song_template_helpers import app
from PySide6.QtWidgets import QPushButton
from song_xml_video_helpers import video_linked_song_xml
from video_mashup.queries.read_song_xml_sequence import ReadSongXmlSequence
from video_mashup.views.song_xml_chooser import SongXmlChooser


def test_song_xml_chooser_parses_xml_once_when_choosing(tmp_path: Path, monkeypatch) -> None:
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(video_linked_song_xml())
    parse_count = {"value": 0}
    original = ReadSongXmlSequence.call

    def counting_call(self, *, xml_path: str):
        parse_count["value"] = parse_count["value"] + 1
        sequence = original(self, xml_path=xml_path)
        return sequence

    monkeypatch.setattr(ReadSongXmlSequence, "call", counting_call)
    app()
    loaded = []
    chooser = SongXmlChooser(choose_xml_file=lambda: str(xml_path), on_loaded=loaded.append)
    choose = chooser.findChild(QPushButton, "choose_song_xml")
    choose.click()
    assert parse_count["value"] == 1
    assert loaded == [4]
