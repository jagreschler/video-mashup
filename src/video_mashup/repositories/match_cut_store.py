import sqlite3
from pathlib import Path

from video_mashup.value_objects.match_cut import MatchCut

_CUTS = """
CREATE TABLE IF NOT EXISTS match_cuts (
    path_a TEXT NOT NULL, path_b TEXT NOT NULL, time_a REAL NOT NULL, time_b REAL NOT NULL,
    distance INTEGER NOT NULL, similarity REAL, kind TEXT NOT NULL,
    PRIMARY KEY (path_a, path_b, time_a, time_b, kind)
)
"""
_VIDEOS = """
CREATE TABLE IF NOT EXISTS match_cut_videos (
    path TEXT PRIMARY KEY, mtime_ns INTEGER NOT NULL, file_size INTEGER NOT NULL,
    sample_fps REAL NOT NULL, embedded INTEGER NOT NULL, min_similarity REAL NOT NULL,
    max_distance INTEGER NOT NULL
)
"""


class MatchCutStore:
    def __init__(self, *, path: str) -> None:
        self._path = Path(path).expanduser()

    def replace(
        self, *, cuts: tuple[MatchCut, ...], kinds: tuple[str, ...], videos: tuple, min_similarity: float,
        max_distance: int, paths: tuple[str, ...] | None = None,
    ) -> None:
        connection = self._connect()
        try:
            if paths is None:
                connection.execute("DELETE FROM match_cuts")
                connection.execute("DELETE FROM match_cut_videos")
            else:
                self._delete_paths(connection=connection, paths=paths)
            for cut, kind in zip(cuts, kinds):
                connection.execute(
                    "INSERT INTO match_cuts (path_a, path_b, time_a, time_b, distance, similarity, kind) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (cut.path_a, cut.path_b, cut.time_a, cut.time_b, cut.distance, cut.similarity, kind),
                )
            for video, embedded in videos:
                connection.execute(
                    "INSERT OR REPLACE INTO match_cut_videos "
                    "(path, mtime_ns, file_size, sample_fps, embedded, min_similarity, max_distance) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (
                        video.path, video.mtime_ns, video.file_size, video.sample_fps, embedded,
                        min_similarity, max_distance,
                    ),
                )
            connection.commit()
        finally:
            connection.close()

    def built_videos(self) -> dict[str, tuple[int, int, float, int, float, int]]:
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT path, mtime_ns, file_size, sample_fps, embedded, min_similarity, max_distance "
                "FROM match_cut_videos",
            ).fetchall()
        finally:
            connection.close()
        built = {}
        for row in rows:
            built[row[0]] = (int(row[1]), int(row[2]), float(row[3]), int(row[4]), float(row[5]), int(row[6]))
        return built

    def load_cuts(self, *, kind: str) -> tuple[MatchCut, ...]:
        connection = self._connect()
        try:
            rows = connection.execute(
                "SELECT path_a, path_b, time_a, time_b, distance, similarity FROM match_cuts WHERE kind = ?",
                (kind,),
            ).fetchall()
        finally:
            connection.close()
        cuts = []
        for row in rows:
            similarity = row[5]
            if similarity is not None:
                similarity = float(similarity)
            cuts.append(MatchCut(
                path_a=row[0], path_b=row[1], time_a=float(row[2]), time_b=float(row[3]),
                distance=int(row[4]), similarity=similarity,
            ))
        return tuple(cuts)

    def _delete_paths(self, *, connection, paths: tuple[str, ...]) -> None:
        if len(paths) == 0:
            return
        placeholders = ",".join("?" for _ in paths)
        connection.execute(
            f"DELETE FROM match_cuts WHERE path_a IN ({placeholders}) OR path_b IN ({placeholders})",
            paths + paths,
        )
        connection.execute(
            f"DELETE FROM match_cut_videos WHERE path IN ({placeholders})",
            paths,
        )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._path)
        connection.execute(_CUTS)
        connection.execute(_VIDEOS)
        return connection
