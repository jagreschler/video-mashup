import sqlite3
from pathlib import Path


def connect(db_path: Path) -> sqlite3.Connection:
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    return connection


def video_rows(db_path: Path) -> list[sqlite3.Row]:
    connection = connect(db_path)
    rows = connection.execute(
        "SELECT id, path, file_size, mtime_ns, fps, duration, sample_fps FROM videos ORDER BY path",
    ).fetchall()
    connection.close()
    return list(rows)


def frame_rows(db_path: Path) -> list[sqlite3.Row]:
    connection = connect(db_path)
    rows = connection.execute(
        "SELECT id, video_id, time, fingerprint FROM frames ORDER BY video_id, time, id",
    ).fetchall()
    connection.close()
    return list(rows)


def table_names(db_path: Path) -> set[str]:
    connection = connect(db_path)
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'",
    ).fetchall()
    connection.close()
    names = set()
    for row in rows:
        names.add(row["name"])
    return names


def dump_database(db_path: Path) -> tuple[tuple, tuple]:
    videos = []
    for row in video_rows(db_path):
        videos.append(tuple(row))
    frames = []
    for row in frame_rows(db_path):
        frames.append(tuple(row))
    return tuple(videos), tuple(frames)
