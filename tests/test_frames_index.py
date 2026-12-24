import sqlite3
from pathlib import Path

from db_helpers import dump_database
from video_mashup.repositories.fingerprint_store import FingerprintStore


def _legacy_database(db_path: Path) -> None:
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE videos (id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, "
        "file_size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, fps REAL NOT NULL, "
        "duration REAL NOT NULL, sample_fps REAL NOT NULL, video_group TEXT, "
        "width INTEGER, height INTEGER)",
    )
    connection.execute(
        "CREATE TABLE frames (id INTEGER PRIMARY KEY, video_id INTEGER NOT NULL, "
        "time REAL NOT NULL, fingerprint TEXT NOT NULL, embedding BLOB)",
    )
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
        "VALUES ('/videos/beach.mp4', 10, 1, 10.0, 1.0, 2.0, 'beach')",
    )
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps, video_group) "
        "VALUES ('/videos/sunset.mp4', 12, 2, 10.0, 1.0, 2.0, 'sunset')",
    )
    connection.execute(
        "INSERT INTO frames (video_id, time, fingerprint, embedding) "
        "VALUES (1, 0.0, '0000000000000000', X'aa')",
    )
    connection.execute(
        "INSERT INTO frames (video_id, time, fingerprint, embedding) "
        "VALUES (2, 0.5, '1111111111111111', X'bb')",
    )
    connection.commit()
    connection.close()


def _index_names(db_path: Path) -> tuple[str, ...]:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("PRAGMA index_list('frames')").fetchall()
    connection.close()
    names = []
    for row in rows:
        names.append(row[1])
    return tuple(names)


def _embeddings(db_path: Path) -> tuple:
    connection = sqlite3.connect(db_path)
    rows = connection.execute(
        "SELECT id, video_id, time, fingerprint, embedding FROM frames ORDER BY id",
    ).fetchall()
    connection.close()
    dumped = []
    for row in rows:
        dumped.append(tuple(row))
    return tuple(dumped)


def _plan(db_path: Path) -> str:
    connection = sqlite3.connect(db_path)
    rows = connection.execute(
        "EXPLAIN QUERY PLAN SELECT video_id, time, fingerprint FROM frames "
        "WHERE video_id = ? ORDER BY time, id",
        (1,),
    ).fetchall()
    connection.close()
    details = []
    for row in rows:
        details.append(row[3])
    return " ".join(details)


def test_opening_a_database_without_the_index_adds_it_and_keeps_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _legacy_database(db_path)
    before_rows = dump_database(db_path)
    before_embeddings = _embeddings(db_path)
    store = FingerprintStore(path=str(db_path))
    with store:
        names = _index_names(db_path)
    assert "frames_by_video" in names
    assert dump_database(db_path) == before_rows
    assert _embeddings(db_path) == before_embeddings


def test_reading_one_video_frames_uses_the_index(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _legacy_database(db_path)
    store = FingerprintStore(path=str(db_path))
    with store:
        plan = _plan(db_path)
        frames = store.list_frames_for(video_id=1)
    assert "SEARCH" in plan
    assert "SCAN" not in plan
    assert len(frames) == 1
    assert frames[0].fingerprint == "0000000000000000"


def test_opening_twice_changes_nothing(tmp_path: Path) -> None:
    db_path = tmp_path / "fingerprints.sqlite3"
    _legacy_database(db_path)
    store = FingerprintStore(path=str(db_path))
    with store:
        pass
    before_rows = dump_database(db_path)
    before_embeddings = _embeddings(db_path)
    before_indexes = _index_names(db_path)
    again = FingerprintStore(path=str(db_path))
    with again:
        pass
    assert dump_database(db_path) == before_rows
    assert _embeddings(db_path) == before_embeddings
    assert _index_names(db_path) == before_indexes
