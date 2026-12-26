from pathlib import Path
import sqlite3

from video_mashup.commands.delete_song_template import DeleteSongTemplate
from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.events.song_template_created import EVENT_SONG_TEMPLATE_CREATED
from video_mashup.events.song_template_deleted import EVENT_SONG_TEMPLATE_DELETED
from video_mashup.factories.build_event_bus import BuildEventBus
from video_mashup.repositories.song_library import SongLibrary


def test_import_publishes_created_and_refreshes_template_count(tmp_path: Path) -> None:
    xml_path = _write_xml(folder=tmp_path)
    db_path = tmp_path / "fingerprints.sqlite3"
    bus, recorder = _bus(event_name=EVENT_SONG_TEMPLATE_CREATED)
    importer = ImportSongXml()
    importer.call(xml_path=str(xml_path), db_path=str(db_path), name="Sunset Drive", event_bus=bus)
    stored = _song(db_path=db_path, name="Sunset Drive")
    assert stored.song_template_count == 1
    assert recorder.names == ["Sunset Drive"]
    importer.call(
        xml_path=str(xml_path), db_path=str(db_path), name="Sunset Drive",
        template_name="Sunset Drive (Version 2)", event_bus=bus,
    )
    stored = _song(db_path=db_path, name="Sunset Drive")
    assert stored.song_template_count == 2
    assert recorder.names == ["Sunset Drive", "Sunset Drive (Version 2)"]


def test_delete_publishes_deleted_and_refreshes_template_count(tmp_path: Path) -> None:
    xml_path = _write_xml(folder=tmp_path)
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    importer.call(xml_path=str(xml_path), db_path=str(db_path), name="Sunset Drive")
    importer.call(
        xml_path=str(xml_path), db_path=str(db_path), name="Sunset Drive",
        template_name="Sunset Drive (Version 2)",
    )
    bus, recorder = _bus(event_name=EVENT_SONG_TEMPLATE_DELETED)
    deleter = DeleteSongTemplate()
    deleted = deleter.call(db_path=str(db_path), name="Sunset Drive (Version 2)", event_bus=bus)
    assert deleted is True
    stored = _song(db_path=db_path, name="Sunset Drive")
    assert stored.song_template_count == 1
    deleted = deleter.call(db_path=str(db_path), name="Sunset Drive", event_bus=bus)
    assert deleted is True
    stored = _song(db_path=db_path, name="Sunset Drive")
    assert stored.song_template_count == 0
    assert recorder.names == ["Sunset Drive (Version 2)", "Sunset Drive"]
    missing = deleter.call(db_path=str(db_path), name="Ocean Waves", event_bus=bus)
    assert missing is False


def test_old_database_backfills_song_template_count(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _write_old_database(db_path=db_path)
    sunset = _song(db_path=db_path, name="Sunset Drive")
    ocean = _song(db_path=db_path, name="Ocean Waves")
    assert sunset.song_template_count == 1
    assert ocean.song_template_count == 0


def _bus(*, event_name: str):
    builder = BuildEventBus()
    bus = builder.call()
    recorder = _Recorder()
    bus.subscribe(event_name=event_name, handler=recorder)
    return bus, recorder


def _song(*, db_path: Path, name: str):
    library = SongLibrary(path=str(db_path))
    stored = library.find(name=name)
    assert stored is not None
    return stored


def _write_old_database(*, db_path: Path) -> None:
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE songs (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, "
        "source_path TEXT NOT NULL, audio_path TEXT, duration_seconds REAL NOT NULL, "
        "cuts_json TEXT NOT NULL, created_at TEXT NOT NULL, speaking_json TEXT NOT NULL DEFAULT '[]', "
        "artist TEXT NOT NULL DEFAULT '')"
    )
    connection.execute(
        "CREATE TABLE song_templates (id INTEGER PRIMARY KEY, song_id INTEGER NOT NULL, "
        "name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL, duration_seconds REAL NOT NULL, "
        "created_at TEXT NOT NULL)"
    )
    connection.execute(
        "INSERT INTO songs (name, source_path, duration_seconds, cuts_json, created_at) "
        "VALUES ('Sunset Drive', '', 8.0, '[]', '2026-01-01T00:00:00+00:00')"
    )
    connection.execute(
        "INSERT INTO songs (name, source_path, duration_seconds, cuts_json, created_at) "
        "VALUES ('Ocean Waves', '', 8.0, '[]', '2026-01-01T00:00:00+00:00')"
    )
    connection.execute(
        "INSERT INTO song_templates (song_id, name, source_path, duration_seconds, created_at) "
        "VALUES (1, 'Sunset Drive', 'sunset.xml', 1.0, '2026-01-01T00:00:00+00:00')"
    )
    connection.commit()
    connection.close()


def _write_xml(*, folder: Path) -> Path:
    xml_path = folder / "sunset.xml"
    xml_path.write_text(
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        "<track><clipitem><start>0</start><end>30</end></clipitem></track>"
        "</audio></media></sequence></xmeml>"
    )
    return xml_path


class _Recorder:
    def __init__(self) -> None:
        self.names: list[str] = []

    def call(self, *, event) -> None:
        self.names.append(event.template_name)
