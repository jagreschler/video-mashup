import os
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtWidgets import QApplication
from video_mashup.queries.load_ui_choices import LoadUiChoices
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.views.mashup_window import MashupWindow


def save_song(*, db_path: Path, audio_path: str) -> None:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="Sunset Drive", source_path="", audio_path=audio_path, duration_seconds=8.0,
        cuts=(), created_at="2024-01-02T00:00:00+00:00", artist="The Horizon")
    library.save(song=song)


def import_window(*, db_path: Path, choose_xml_file=None) -> MashupWindow:
    app()
    loader = LoadUiChoices()
    choices = loader.call(db_path=str(db_path))
    return MashupWindow(
        db_path=str(db_path), choices=choices, output_folder=str(db_path.parent),
        choose_xml_file=choose_xml_file)


def app() -> QApplication:
    existing = QApplication.instance()
    if existing is not None:
        return existing
    return QApplication([])


def write_plain_xml(*, folder: Path) -> Path:
    xml_path = folder / "sunset-drive.xml"
    xml_path.write_text(
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        "<track><clipitem><start>0</start><end>30</end></clipitem></track>"
        "<track><clipitem><start>30</start><end>60</end></clipitem>"
        "<clipitem><start>60</start><end>90</end></clipitem></track>"
        "</audio></media></sequence></xmeml>")
    return xml_path
