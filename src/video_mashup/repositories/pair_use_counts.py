import sqlite3
from pathlib import Path

from video_mashup.value_objects.frame_pair import FramePair

_PAIR_USES = """
CREATE TABLE IF NOT EXISTS pair_uses (
    path_a TEXT NOT NULL, time_a REAL NOT NULL, path_b TEXT NOT NULL, time_b REAL NOT NULL,
    uses INTEGER NOT NULL, PRIMARY KEY (path_a, time_a, path_b, time_b)
)
"""


class PairUseCounts:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def add(self, *, connection, pairs) -> None:
        connection.execute(_PAIR_USES)
        for pair in pairs:
            connection.execute(
                "INSERT INTO pair_uses (path_a, time_a, path_b, time_b, uses) VALUES (?, ?, ?, ?, 1) "
                "ON CONFLICT(path_a, time_a, path_b, time_b) DO UPDATE SET uses = uses + 1",
                (pair.path_a, pair.time_a, pair.path_b, pair.time_b),
            )

    def load(self) -> dict:
        if self._path.is_file() is False:
            return {}
        connection = sqlite3.connect(self._path)
        try:
            connection.execute(_PAIR_USES)
            rows = connection.execute(
                "SELECT path_a, time_a, path_b, time_b, uses FROM pair_uses",
            ).fetchall()
        finally:
            connection.close()
        counts = {}
        for row in rows:
            pair = FramePair(path_a=row[0], time_a=float(row[1]), path_b=row[2], time_b=float(row[3]))
            counts[pair] = int(row[4])
        return counts
