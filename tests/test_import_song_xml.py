import sqlite3
from pathlib import Path

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.queries.list_song_xml_tracks import ListSongXmlTracks
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore


def test_list_song_xml_tracks_reports_each_audio_track(tmp_path: Path) -> None:
    xml_path, audio = _write_song(
        folder=tmp_path, stem="sunset", track1=((30, 60),), track2=((0, 30), (60, 90)), track3=((0, 90),),
    )
    lister = ListSongXmlTracks()
    tracks = lister.call(xml_path=str(xml_path))
    assert len(tracks) == 3
    assert tracks[0].number == 1
    assert tracks[0].clip_count == 1
    assert tracks[0].audio_path == str(audio)
    assert tracks[1].number == 2
    assert tracks[1].clip_count == 2
    assert tracks[2].number == 3
    assert tracks[2].clip_count == 1


def test_import_song_xml_uses_track_two_as_speaking(tmp_path: Path) -> None:
    xml_path, audio = _write_song(
        folder=tmp_path, stem="sunset", track1=((0, 30),), track2=((30, 60),), track3=((60, 90),),
    )
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    song = importer.call(
        xml_path=str(xml_path), db_path=str(db_path), speaking_track=2, song_tracks=(1, 2),
    )
    assert song.audio_path == str(audio)
    assert song.cuts == (1.0,)
    assert song.speaking_ranges == ((1.0, 2.0),)
    assert song.duration_seconds == 2.0


def test_import_song_xml_defaults_to_no_speaking_track(tmp_path: Path) -> None:
    xml_path, _audio = _write_song(
        folder=tmp_path, stem="ocean", track1=((30, 60),), track2=((0, 30), (60, 90)), track3=((0, 90),),
    )
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    song = importer.call(xml_path=str(xml_path), db_path=str(db_path))
    assert song.speaking_ranges == ()
    assert song.cuts == (1.0, 2.0)
    assert song.duration_seconds == 3.0


def test_song_library_upgrades_an_old_songs_table(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE songs (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL, "
        "audio_path TEXT, duration_seconds REAL NOT NULL, cuts_json TEXT NOT NULL, created_at TEXT NOT NULL)"
    )
    connection.execute(
        "INSERT INTO songs (name, source_path, audio_path, duration_seconds, cuts_json, created_at) "
        "VALUES ('ocean', 'ocean.mp4', NULL, 4.0, '[1.0]', '2024-01-01')"
    )
    connection.commit()
    connection.close()
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="ocean")
    assert stored is not None
    templates = SongTemplateStore(path=str(db_path))
    found = templates.find(name="ocean")
    assert found is not None
    assert found.cuts[0].end_seconds == 1.0
    listed = library.list_all()
    assert len(listed) == 1


def test_import_song_xml_rerun_updates_the_same_row(tmp_path: Path) -> None:
    xml_path, _audio = _write_song(
        folder=tmp_path, stem="sunset", track1=((30, 60),), track2=((0, 30), (60, 90)), track3=(),
    )
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    importer.call(xml_path=str(xml_path), db_path=str(db_path), speaking_track=1)
    xml_path.write_text(_xml(track1=((0, 30),), track2=((30, 90),), track3=(), audio_url=None))
    updated = importer.call(xml_path=str(xml_path), db_path=str(db_path), speaking_track=1, name="sunset")
    library = SongLibrary(path=str(db_path))
    listed = library.list_all()
    assert len(listed) == 1
    assert updated.cuts == (1.0,)
    templates = SongTemplateStore(path=str(db_path))
    found = templates.find(name="sunset")
    assert found is not None
    assert found.cuts[0].speaking is True
    assert found.cuts[0].end_seconds == 1.0
    assert listed[0].audio_path == str(tmp_path / "sunset.mp3")


def _write_song(*, folder: Path, stem: str, track1, track2, track3):
    audio = folder / f"{stem}.mp3"
    audio.write_bytes(b"")
    xml_path = folder / f"{stem}.xml"
    xml_path.write_text(_xml(track1=track1, track2=track2, track3=track3, audio_url=_file_url(path=audio)))
    return xml_path, audio


def _file_url(*, path: Path) -> str:
    return f"file://localhost{path}"


def _xml(*, track1, track2, track3, audio_url: str | None) -> str:
    file_xml = ""
    if audio_url is not None:
        file_xml = f"<file><pathurl>{audio_url}</pathurl></file>"
    return (
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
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
