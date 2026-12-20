import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from video_mashup.value_objects.refined_cut import RefinedCut

_CUTS = """
CREATE TABLE IF NOT EXISTS refined_cuts (
    path_a TEXT NOT NULL, path_b TEXT NOT NULL, coarse_out REAL NOT NULL, coarse_in REAL NOT NULL,
    refined_out REAL NOT NULL, refined_in REAL NOT NULL, similarity REAL NOT NULL, updated_at TEXT NOT NULL,
    PRIMARY KEY (path_a, path_b, coarse_out, coarse_in)
)
"""


class RefinedCutCache:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def find(self, *, path_a: str, path_b: str, coarse_out: float, coarse_in: float) -> RefinedCut | None:
        connection = self._connect()
        try:
            row = connection.execute(
                "SELECT path_a, path_b, coarse_out, coarse_in, refined_out, refined_in, similarity "
                "FROM refined_cuts WHERE path_a = ? AND path_b = ? AND ("
                "(coarse_out = ? AND coarse_in = ?) OR (refined_out = ? AND refined_in = ?))",
                (
                    path_a, path_b, round(coarse_out, 3), round(coarse_in, 3),
                    round(coarse_out, 3), round(coarse_in, 3),
                ),
            ).fetchone()
        finally:
            connection.close()
        if row is None:
            return None
        return self._cut(row=row)

    def save(self, *, cut: RefinedCut) -> None:
        connection = self._connect()
        try:
            connection.execute(
                "INSERT OR REPLACE INTO refined_cuts "
                "(path_a, path_b, coarse_out, coarse_in, refined_out, refined_in, similarity, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    cut.path_a, cut.path_b, round(cut.coarse_out, 3), round(cut.coarse_in, 3),
                    round(cut.refined_out, 3), round(cut.refined_in, 3), cut.similarity,
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
            connection.commit()
        finally:
            connection.close()

    def delete_for_paths(self, *, paths: tuple[str, ...]) -> int:
        if len(paths) == 0:
            connection = self._connect()
            connection.close()
            return 0
        placeholders = ",".join("?" for _ in paths)
        query = (
            f"DELETE FROM refined_cuts WHERE path_a IN ({placeholders}) "
            f"OR path_b IN ({placeholders})"
        )
        connection = self._connect()
        try:
            cursor = connection.execute(query, paths + paths)
            connection.commit()
            return int(cursor.rowcount)
        finally:
            connection.close()

    def load_all(self) -> dict[tuple[str, str, float, float], RefinedCut]:
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT path_a, path_b, coarse_out, coarse_in, refined_out, refined_in, similarity FROM refined_cuts",
            ).fetchall()
        finally:
            connection.close()
        loaded: dict[tuple[str, str, float, float], RefinedCut] = {}
        for row in rows:
            cut = self._cut(row=row)
            loaded[(cut.path_a, cut.path_b, round(cut.coarse_out, 3), round(cut.coarse_in, 3))] = cut
        return loaded

    def _cut(self, *, row) -> RefinedCut:
        return RefinedCut(
            path_a=row[0], path_b=row[1], coarse_out=float(row[2]), coarse_in=float(row[3]),
            refined_out=float(row[4]), refined_in=float(row[5]), similarity=float(row[6]),
        )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_CUTS)
        return connection
