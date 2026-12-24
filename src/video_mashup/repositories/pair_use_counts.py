import sqlite3
from pathlib import Path

_PAIR_USES = """
CREATE TABLE IF NOT EXISTS pair_uses (
    path_a TEXT NOT NULL, path_b TEXT NOT NULL, uses INTEGER NOT NULL,
    PRIMARY KEY (path_a, path_b)
)
"""


class PairUseCounts:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def add(self, *, connection, pairs) -> None:
        connection.execute(_PAIR_USES)
        for pair in pairs:
            path_a, path_b = pair
            connection.execute(
                "INSERT INTO pair_uses (path_a, path_b, uses) VALUES (?, ?, 1) "
                "ON CONFLICT(path_a, path_b) DO UPDATE SET uses = uses + 1",
                (path_a, path_b),
            )

    def load(self) -> dict:
        if self._path.is_file() is False:
            return {}
        connection = sqlite3.connect(self._path)
        try:
            connection.execute(_PAIR_USES)
            rows = connection.execute("SELECT path_a, path_b, uses FROM pair_uses").fetchall()
        finally:
            connection.close()
        counts = {}
        for row in rows:
            counts[(row[0], row[1])] = int(row[2])
        return counts
