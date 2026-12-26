import sqlite3
from pathlib import Path

import pytest
from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.commands.import_song_xml_folder import ImportSongXmlFolder
from video_mashup.repositories.song_library import SongLibrary


def test_import_song_xml_saves_cuts_speaking_and_audio(tmp_path: Path) -> None:
    xml_path, audio = _write_song(folder=tmp_path, stem="sunset", speaking=(30, 60), cuts=((0, 30), (60, 90)))
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    song = importer.call(xml_path=str(xml_path), db_path=str(db_path))
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    assert stored is not None
    assert song.audio_path == str(audio)
    assert stored.audio_path == str(audio)
    assert stored.cuts == (1.0, 2.0)
    assert stored.speaking_ranges == ((1.0, 2.0),)
    assert stored.source_path == str(xml_path)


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
    assert stored.cuts == (1.0,)
    assert stored.speaking_ranges == ()
    listed = library.list_all()
    assert len(listed) == 1


def test_import_song_xml_folder_sorts_and_rejects_missing(tmp_path: Path) -> None:
    folder = tmp_path / "songs"
    folder.mkdir()
    _write_song(folder=folder, stem="sunset", speaking=(0, 30), cuts=((30, 60),))
    _write_song(folder=folder, stem="ocean", speaking=(), cuts=((0, 30),))
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXmlFolder()
    saved = importer.call(folder=str(folder), db_path=str(db_path))
    names = []
    for song in saved:
        names.append(song.name)
    assert names == ["ocean", "sunset"]
    empty = tmp_path / "empty"
    empty.mkdir()
    assert importer.call(folder=str(empty), db_path=str(db_path)) == ()
    with pytest.raises(FileNotFoundError):
        importer.call(folder=str(tmp_path / "missing"), db_path=str(db_path))


def test_import_song_xml_rerun_updates_the_same_row(tmp_path: Path) -> None:
    xml_path, _audio = _write_song(folder=tmp_path, stem="sunset", speaking=(30, 60), cuts=((0, 30), (60, 90)))
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    importer.call(xml_path=str(xml_path), db_path=str(db_path))
    xml_path.write_text(_xml(speaking=(0, 30), cuts=((30, 90),), audio_url=None))
    updated = importer.call(xml_path=str(xml_path), db_path=str(db_path), name="sunset")
    library = SongLibrary(path=str(db_path))
    listed = library.list_all()
    assert len(listed) == 1
    assert updated.cuts == (1.0,)
    assert listed[0].speaking_ranges == ((0.0, 1.0),)
    assert listed[0].audio_path is None


def _write_song(*, folder: Path, stem: str, speaking, cuts):
    audio = folder / f"{stem}.mp3"
    audio.write_bytes(b"")
    xml_path = folder / f"{stem}.xml"
    xml_path.write_text(_xml(speaking=speaking, cuts=cuts, audio_url=_file_url(path=audio)))
    return xml_path, audio


def _file_url(*, path: Path) -> str:
    return f"file://localhost{path}"


def _xml(*, speaking, cuts, audio_url: str | None) -> str:
    file_xml = ""
    if audio_url is not None:
        file_xml = f"<file><pathurl>{audio_url}</pathurl></file>"
    track1 = _track(clips=_clip_list(bounds=speaking), file_xml=file_xml)
    track2 = _track(clips=cuts, file_xml=file_xml)
    return (
        "<xmeml version=\"5\"><sequence><rate><timebase>30</timebase>"
        "<ntsc>FALSE</ntsc></rate><media><audio>"
        f"{track1}{track2}</audio></media></sequence></xmeml>"
    )


def _clip_list(*, bounds) -> tuple:
    if len(bounds) == 0:
        return ()
    return (bounds,)


def _track(*, clips, file_xml: str) -> str:
    items = []
    for start, end in clips:
        items.append(f"<clipitem><start>{start}</start><end>{end}</end>{file_xml}</clipitem>")
    body = "".join(items)
    return f"<track>{body}</track>"
