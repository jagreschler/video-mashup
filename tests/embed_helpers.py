import sqlite3
from pathlib import Path

from db_helpers import video_rows
from video_mashup.commands.embed_videos import EmbedVideos


class FakeEmbedFrames:
    def __init__(self) -> None:
        self.calls = 0
        self.frames = 0

    def call(self, *, frames: list) -> list[bytes]:
        self.calls = self.calls + 1
        payloads: list[bytes] = []
        for index, _frame in enumerate(frames):
            marker = self.frames + index
            payloads.append(f"fake-{marker}".encode())
        self.frames = self.frames + len(frames)
        return payloads


def embed_videos(*, db_path: Path, fake: FakeEmbedFrames, group: str | None = None):
    embedder = EmbedVideos()
    return embedder.call(db_path=str(db_path), group=group, embed_frames=fake)


def embeddings_for(*, db_path: Path, marker: str) -> tuple:
    paths = {row["id"]: row["path"] for row in video_rows(db_path)}
    connection = sqlite3.connect(db_path)
    rows = connection.execute(
        "SELECT video_id, time, embedding FROM frames ORDER BY video_id, time, id",
    ).fetchall()
    connection.close()
    found = []
    for video_id, time, embedding in rows:
        if marker in paths[video_id]:
            found.append((time, embedding))
    return tuple(found)


def dump_embeddings(db_path: Path) -> tuple:
    connection = sqlite3.connect(db_path)
    rows = connection.execute(
        "SELECT id, video_id, time, embedding FROM frames ORDER BY id",
    ).fetchall()
    connection.close()
    dumped = []
    for row in rows:
        dumped.append(tuple(row))
    return tuple(dumped)


def clear_embedding(*, db_path: Path, marker: str, time: float) -> None:
    paths = {row["id"]: row["path"] for row in video_rows(db_path)}
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT id, video_id, time FROM frames").fetchall()
    for frame_id, video_id, frame_time in rows:
        if marker in paths[video_id] and frame_time == time:
            connection.execute("UPDATE frames SET embedding = NULL WHERE id = ?", (frame_id,))
    connection.commit()
    connection.close()
