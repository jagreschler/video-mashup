import sqlite3
from pathlib import Path

from video_mashup.repositories.song_library import SongLibrary
from video_mashup.repositories.song_template_store import SongTemplateStore


def test_opening_song_library_migrates_legacy_json_columns(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _write_legacy(db_path=db_path)
    library = SongLibrary(path=str(db_path))
    stored = library.find(name="sunset")
    assert stored is not None
    assert stored.song_template_count == 1
    song_id = library.find_id(name="sunset")
    assert song_id is not None
    templates = SongTemplateStore(path=str(db_path))
    found = templates.find(name="sunset")
    assert found is not None
    assert found.song_id == song_id
    assert len(found.cuts) == 3
    assert found.cuts[0].start_seconds == 0.0
    assert found.cuts[0].end_seconds == 2.0
    assert found.cuts[0].speaking is True
    assert found.cuts[1].start_seconds == 2.0
    assert found.cuts[1].end_seconds == 4.0
    assert found.cuts[1].speaking is False
    assert found.cuts[2].end_seconds == 6.0
    names = _column_names(db_path=db_path)
    assert "cuts_json" not in names
    assert "speaking_json" not in names
    again = SongLibrary(path=str(db_path))
    reopened = again.find(name="sunset")
    assert reopened is not None
    assert reopened.song_template_count == 1
    listed = templates.list_for_song(song_id=song_id)
    assert len(listed) == 1
    assert "cuts_json" not in _column_names(db_path=db_path)


def _write_legacy(*, db_path: Path) -> None:
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE songs (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, source_path TEXT NOT NULL, "
        "audio_path TEXT, duration_seconds REAL NOT NULL, cuts_json TEXT NOT NULL, created_at TEXT NOT NULL, "
        "speaking_json TEXT NOT NULL DEFAULT '[]')"
    )
    connection.execute(
        "INSERT INTO songs (name, source_path, audio_path, duration_seconds, cuts_json, created_at, speaking_json) "
        "VALUES ('sunset', 'sunset.mp4', NULL, 6.0, '[2.0, 4.0]', '2026-01-01T00:00:00+00:00', '[[0.0, 2.0]]')"
    )
    connection.commit()
    connection.close()


def _column_names(*, db_path: Path) -> list[str]:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("PRAGMA table_info(songs)").fetchall()
    connection.close()
    names = []
    for row in rows:
        names.append(row[1])
    return names
