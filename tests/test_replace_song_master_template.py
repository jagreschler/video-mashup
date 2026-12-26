from pathlib import Path

import pytest
from replace_song_master_helpers import save_song_with_templates, write_master_xml
from scan_helpers import run_cli
from song_xml_video_helpers import video_linked_song_xml
from video_mashup.commands.replace_song_master_template import ReplaceSongMasterTemplate
from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore


def test_replace_master_template_keeps_one_template_and_song_video(tmp_path: Path) -> None:
    db_path, video = save_song_with_templates(folder=tmp_path)
    xml_path = tmp_path / "sunset_master.xml"
    write_master_xml(path=xml_path, quiet=((0, 30),), song=((30, 60), (60, 90)))
    command = ReplaceSongMasterTemplate()
    song = command.call(
        song_name="sunset", xml_path=str(xml_path), db_path=str(db_path),
        quiet_track=1, song_tracks=(1, 2),
    )
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    song_id = library.find_id(name="sunset")
    store = SongTemplateStore(path=str(db_path))
    templates = store.list_for_song(song_id=song_id)
    assert stored is not None
    assert stored.source_path == str(video)
    assert stored.artist == "Ocean"
    assert stored.song_template_count == 1
    assert stored.duration_seconds == 3.0
    assert len(templates) == 1
    assert templates[0].name == "sunset"
    assert len(templates[0].cuts) == 3
    assert templates[0].cuts[0].speaking is True
    assert templates[0].cuts[1].speaking is False
    assert song.cuts == (1.0, 2.0)
    assert song.speaking_ranges == ((0.0, 1.0),)


def test_replace_master_template_ignores_video_linked_audio(tmp_path: Path) -> None:
    db_path, _video = save_song_with_templates(folder=tmp_path)
    xml_path = tmp_path / "sunset_master.xml"
    xml_path.write_text(video_linked_song_xml())
    command = ReplaceSongMasterTemplate()
    song = command.call(
        song_name="sunset", xml_path=str(xml_path), db_path=str(db_path),
        quiet_track=1, song_tracks=(1, 2, 3),
    )
    store = SongTemplateStore(path=str(db_path))
    found = store.find(name="sunset")
    assert found is not None
    assert len(found.cuts) == 22
    assert found.duration_seconds == 78.0
    assert song.ignored_video_clips == 4
    assert song.duration_seconds == 78.0


def test_replace_master_template_rerun_stays_at_one_template(tmp_path: Path) -> None:
    db_path, _video = save_song_with_templates(folder=tmp_path)
    first = tmp_path / "sunset_master.xml"
    write_master_xml(path=first, quiet=((0, 30),), song=((30, 90),))
    command = ReplaceSongMasterTemplate()
    command.call(
        song_name="sunset", xml_path=str(first), db_path=str(db_path),
        quiet_track=1, song_tracks=(1, 2),
    )
    second = tmp_path / "ocean_master.xml"
    write_master_xml(path=second, quiet=(), song=((0, 30), (30, 60)))
    command.call(
        song_name="sunset", xml_path=str(second), db_path=str(db_path),
        quiet_track=None, song_tracks=(2,),
    )
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    song_id = library.find_id(name="sunset")
    store = SongTemplateStore(path=str(db_path))
    templates = store.list_for_song(song_id=song_id)
    assert stored is not None
    assert stored.song_template_count == 1
    assert len(templates) == 1
    assert templates[0].name == "sunset"
    assert templates[0].source_path == str(second)
    assert len(templates[0].cuts) == 2
    assert templates[0].cuts[0].end_seconds == 1.0


def test_replace_master_template_missing_song_raises_and_cli_fails(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    xml_path = tmp_path / "sunset_master.xml"
    write_master_xml(path=xml_path, quiet=(), song=((0, 30),))
    command = ReplaceSongMasterTemplate()
    with pytest.raises(ValueError, match="Song not found"):
        command.call(song_name="sunset", xml_path=str(xml_path), db_path=str(db_path))
    result = run_cli(["replace-template", "sunset", str(xml_path), "--db", str(db_path)])
    assert result.returncode != 0
    assert "Song not found" in result.stderr


def test_replace_template_cli_uses_quiet_track(tmp_path: Path) -> None:
    db_path, _video = save_song_with_templates(folder=tmp_path)
    xml_path = tmp_path / "sunset_master.xml"
    write_master_xml(path=xml_path, quiet=((0, 30),), song=((30, 90),))
    result = run_cli([
        "replace-template", "sunset", str(xml_path), "--db", str(db_path), "--quiet-track", "1",
    ])
    assert result.returncode == 0, result.stderr
    assert "sunset" in result.stdout
    store = SongTemplateStore(path=str(db_path))
    found = store.find(name="sunset")
    assert found is not None
    assert found.cuts[0].speaking is True
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    assert stored is not None
    assert stored.song_template_count == 1


def test_replace_template_cli_rejects_invalid_song_tracks(tmp_path: Path) -> None:
    db_path, _video = save_song_with_templates(folder=tmp_path)
    xml_path = tmp_path / "sunset_master.xml"
    write_master_xml(path=xml_path, quiet=(), song=((0, 30),))
    result = run_cli([
        "replace-template", "sunset", str(xml_path), "--db", str(db_path), "--song-tracks", "abc",
    ])
    assert result.returncode != 0
    assert result.stderr != ""
    assert "Traceback" not in result.stderr
