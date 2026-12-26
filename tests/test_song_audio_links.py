import sqlite3
from pathlib import Path

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.repositories.audio_library import AudioLibrary
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.value_objects.audio_file import AudioFile
from video_mashup.value_objects.song_cuts import SongCuts


def test_song_library_saves_artist_and_upgrades_an_old_table(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE songs (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL, "
        "audio_path TEXT, duration_seconds REAL NOT NULL, cuts_json TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    connection.execute(
        "INSERT INTO songs (name, source_path, audio_path, duration_seconds, cuts_json, created_at) "
        "VALUES ('Ocean', 'ocean.mp4', NULL, 4.0, '[1.0]', '2024-01-01')"
    )
    connection.commit()
    connection.close()
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="Ocean")
    assert stored is not None
    assert stored.artist == ""
    assert stored.speaking_ranges == ()
    song = SongCuts(
        name="Sunset", source_path="sunset.xml", audio_path="sunset.mp3", duration_seconds=3.0,
        cuts=(1.0,), created_at="2026-01-01T00:00:00+00:00", artist="Ocean Band",
    )
    library.save(song=song)
    loaded = library.find(name="Sunset")
    assert loaded is not None
    assert loaded.artist == "Ocean Band"
    listed = library.list_all()
    assert len(listed) == 2
    assert listed[1].artist == "Ocean Band"


def test_audio_library_links_files_and_keeps_links_on_resave(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name="Sunset", source_path="sunset.xml", audio_path=None, duration_seconds=3.0,
        cuts=(1.0,), created_at="2026-01-01T00:00:00+00:00", artist="Ocean Band",
    )
    library.save(song=song)
    song_id = library.find_id(name="Sunset")
    assert song_id is not None
    audio = AudioLibrary(path=str(db_path))
    first = tmp_path / "sunset.mp3"
    second = tmp_path / "ocean.mp3"
    audio.save(audio=AudioFile(path=str(first), name="sunset", created_at="2026-01-01", song_id=song_id))
    audio.save(audio=AudioFile(path=str(second), name="ocean", created_at="2026-01-01", song_id=song_id))
    linked = audio.list_for_song(song_id=song_id)
    assert len(linked) == 2
    assert linked[0].name == "ocean"
    assert linked[1].name == "sunset"
    audio.save(audio=AudioFile(path=str(first), name="sunset", created_at="2026-01-02", song_id=None))
    kept = audio.list_for_song(song_id=song_id)
    assert len(kept) == 2
    assert kept[1].song_id == song_id
    audio.link_song(path=str(second), song_id=None)
    remaining = audio.list_for_song(song_id=song_id)
    assert len(remaining) == 1
    assert remaining[0].path == str(first)


def test_audio_library_upgrades_an_old_audio_files_table(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE audio_files (path TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    connection.execute(
        "INSERT INTO audio_files (path, name, created_at) VALUES ('sunset.mp3', 'sunset', '2024-01-01')"
    )
    connection.commit()
    connection.close()
    audio = AudioLibrary(path=str(db_path))
    listed = audio.list_all()
    assert len(listed) == 1
    assert listed[0].path == "sunset.mp3"
    assert listed[0].song_id is None


def test_import_song_xml_saves_artist_and_links_audio(tmp_path: Path) -> None:
    audio_path = tmp_path / "sunset.mp3"
    audio_path.write_bytes(b"")
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(_xml(audio_url=_file_url(path=audio_path)))
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    song = importer.call(xml_path=str(xml_path), db_path=str(db_path), artist="Ocean Band")
    assert song.artist == "Ocean Band"
    library = SongLibrary(path=str(db_path))
    song_id = library.find_id(name="sunset")
    assert song_id is not None
    stored = library.find(name="sunset")
    assert stored is not None
    assert stored.artist == "Ocean Band"
    audio = AudioLibrary(path=str(db_path))
    linked = audio.list_for_song(song_id=song_id)
    assert len(linked) == 1
    assert linked[0].path == str(audio_path)
    assert linked[0].song_id == song_id


def _file_url(*, path: Path) -> str:
    return f"file://localhost{path}"


def _xml(*, audio_url: str) -> str:
    file_xml = f"<file><pathurl>{audio_url}</pathurl></file>"
    return (
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        f"<track><clipitem><start>0</start><end>30</end>{file_xml}</clipitem></track>"
        "<track><clipitem><start>30</start><end>60</end></clipitem></track>"
        "</audio></media></sequence></xmeml>"
    )
