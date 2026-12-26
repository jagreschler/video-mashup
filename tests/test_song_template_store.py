from pathlib import Path

from video_mashup.commands.import_song_xml import ImportSongXml
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore
from video_mashup.value_objects.song_cuts import SongCuts
from video_mashup.value_objects.song_segment import SongSegment


def test_song_template_store_saves_and_finds_cuts(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    song_id = _save_song(db_path=db_path, name="sunset")
    store = SongTemplateStore(path=str(db_path))
    cuts = (
        SongSegment(start_seconds=0.0, end_seconds=1.23456, speaking=True),
        SongSegment(start_seconds=1.23456, end_seconds=3.0, speaking=False),
    )
    template_id = store.save(
        song_id=song_id, name="sunset", source_path="sunset.xml", duration_seconds=3.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=cuts,
    )
    found = store.find(name="sunset")
    assert found is not None
    assert found.id == template_id
    assert found.song_id == song_id
    assert found.source_path == "sunset.xml"
    assert len(found.cuts) == 2
    assert found.cuts[0].start_seconds == 0.0
    assert found.cuts[0].end_seconds == 1.235
    assert found.cuts[0].speaking is True
    assert found.cuts[1].speaking is False
    assert found.cuts[1].end_seconds == 3.0


def test_song_template_store_lists_templates_for_one_song(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    song_id = _save_song(db_path=db_path, name="ocean")
    store = SongTemplateStore(path=str(db_path))
    first = (SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=False),)
    second = (SongSegment(start_seconds=0.0, end_seconds=2.0, speaking=True),)
    store.save(
        song_id=song_id, name="v2", source_path="ocean-v2.xml", duration_seconds=2.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=second,
    )
    store.save(
        song_id=song_id, name="v1", source_path="ocean-v1.xml", duration_seconds=1.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=first,
    )
    listed = store.list_for_song(song_id=song_id)
    assert len(listed) == 2
    assert listed[0].name == "v1"
    assert listed[1].name == "v2"
    assert listed[0].cuts[0].end_seconds == 1.0
    assert listed[1].cuts[0].speaking is True


def test_song_template_store_resave_replaces_cuts(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    song_id = _save_song(db_path=db_path, name="sunset")
    store = SongTemplateStore(path=str(db_path))
    original = (
        SongSegment(start_seconds=0.0, end_seconds=1.0, speaking=True),
        SongSegment(start_seconds=1.0, end_seconds=2.0, speaking=False),
    )
    store.save(
        song_id=song_id, name="sunset", source_path="sunset.xml", duration_seconds=2.0,
        created_at="2026-01-01T00:00:00+00:00", cuts=original,
    )
    replacement = (SongSegment(start_seconds=0.0, end_seconds=4.0, speaking=False),)
    store.save(
        song_id=song_id, name="sunset", source_path="sunset-edit.xml", duration_seconds=4.0,
        created_at="2026-01-02T00:00:00+00:00", cuts=replacement,
    )
    found = store.find(name="sunset")
    assert found is not None
    assert found.source_path == "sunset-edit.xml"
    assert found.duration_seconds == 4.0
    assert len(found.cuts) == 1
    assert found.cuts[0].end_seconds == 4.0
    assert found.cuts[0].speaking is False
    listed = store.list_for_song(song_id=song_id)
    assert len(listed) == 1


def test_import_song_xml_writes_template_and_cuts(tmp_path: Path) -> None:
    audio_path = tmp_path / "sunset.mp3"
    audio_path.write_bytes(b"")
    xml_path = tmp_path / "sunset.xml"
    xml_path.write_text(_xml(audio_url=_file_url(path=audio_path)))
    db_path = tmp_path / "fingerprints.sqlite3"
    importer = ImportSongXml()
    importer.call(xml_path=str(xml_path), db_path=str(db_path), speaking_track=1, artist="Sunset Band")
    library = SongLibrary(path=str(db_path))
    song_id = library.find_id(name="sunset")
    assert song_id is not None
    store = SongTemplateStore(path=str(db_path))
    found = store.find(name="sunset")
    assert found is not None
    assert found.song_id == song_id
    assert found.source_path == str(xml_path)
    assert len(found.cuts) == 2
    assert found.cuts[0].start_seconds == 0.0
    assert found.cuts[0].end_seconds == 1.0
    assert found.cuts[0].speaking is True
    assert found.cuts[1].start_seconds == 1.0
    assert found.cuts[1].end_seconds == 2.0
    assert found.cuts[1].speaking is False
    listed = store.list_for_song(song_id=song_id)
    assert len(listed) == 1


def _save_song(*, db_path: Path, name: str) -> int:
    library = SongLibrary(path=str(db_path))
    song = SongCuts(
        name=name, source_path=f"{name}.xml", audio_path=None, duration_seconds=3.0,
        cuts=(1.0,), created_at="2026-01-01T00:00:00+00:00", artist="Sunset Band",
    )
    library.save(song=song)
    song_id = library.find_id(name=name)
    assert song_id is not None
    return song_id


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
