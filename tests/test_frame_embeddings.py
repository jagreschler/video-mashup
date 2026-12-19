import sqlite3
from pathlib import Path

from scan_helpers import run_cli
from scan_helpers import scan_folder
from video_builders import write_solid_video
from video_mashup.commands.embed_videos import EmbedVideos
from video_mashup.entry_points.cli import main
from video_mashup.repositories.fingerprint_store import FingerprintStore


class FakeEmbedFrames:
    def __init__(self) -> None:
        self.calls = 0

    def call(self, *, frames: list) -> list[bytes]:
        self.calls = self.calls + 1
        payloads: list[bytes] = []
        for _frame in frames:
            payloads.append(b"fake-embedding")
        return payloads


def _count(db_path: Path, sql: str, params: tuple = ()) -> int:
    connection = sqlite3.connect(db_path)
    row = connection.execute(sql, params).fetchone()
    connection.close()
    return int(row[0])


def test_opening_legacy_database_adds_embedding_without_losing_rows(tmp_path: Path) -> None:
    db_path = tmp_path / "old.sqlite3"
    connection = sqlite3.connect(db_path)
    connection.execute(
        "CREATE TABLE videos (id INTEGER PRIMARY KEY, path TEXT NOT NULL UNIQUE, "
        "file_size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, fps REAL NOT NULL, "
        "duration REAL NOT NULL, sample_fps REAL NOT NULL, video_group TEXT)",
    )
    connection.execute(
        "CREATE TABLE frames (id INTEGER PRIMARY KEY, video_id INTEGER NOT NULL, "
        "time REAL NOT NULL, fingerprint TEXT NOT NULL)",
    )
    connection.execute(
        "INSERT INTO videos (path, file_size, mtime_ns, fps, duration, sample_fps) "
        "VALUES ('/old/clip.mp4', 10, 1, 10.0, 1.0, 2.0)",
    )
    connection.execute(
        "INSERT INTO frames (video_id, time, fingerprint) VALUES (1, 0.0, '0000000000000000')",
    )
    connection.commit()
    connection.close()
    store = FingerprintStore(path=str(db_path))
    with store:
        connection = store.connection()
        columns = [row[1] for row in connection.execute("PRAGMA table_info(frames)").fetchall()]
        video_count = connection.execute("SELECT COUNT(*) FROM videos").fetchone()[0]
        frame_count = connection.execute("SELECT COUNT(*) FROM frames").fetchone()[0]
        embedding = connection.execute("SELECT embedding FROM frames").fetchone()[0]
    assert "embedding" in columns
    assert video_count == 1
    assert frame_count == 1
    assert embedding is None


def test_embed_is_idempotent_and_skips_the_embedder_on_rerun(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    fake = FakeEmbedFrames()
    embedder = EmbedVideos()
    first = embedder.call(db_path=str(db_path), embed_frames=fake)
    stored = _count(db_path, "SELECT COUNT(*) FROM frames WHERE embedding IS NOT NULL")
    assert first.videos_embedded == 1
    assert first.frames_embedded >= 1
    assert fake.calls >= 1
    assert stored == first.frames_embedded
    second_fake = FakeEmbedFrames()
    second = embedder.call(db_path=str(db_path), embed_frames=second_fake)
    assert second.videos_embedded == 0
    assert second.frames_embedded == 0
    assert second.already_embedded == stored
    assert second_fake.calls == 0


def test_embed_group_only_embeds_that_group(tmp_path: Path) -> None:
    beach = tmp_path / "beach"
    trip = tmp_path / "trip"
    beach.mkdir()
    trip.mkdir()
    write_solid_video(path=beach / "beach.mp4", kind="checker", frame_count=12, fps=10.0)
    write_solid_video(path=trip / "trip.mp4", kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    assert run_cli(["scan", str(beach), "--db", str(db_path), "--group", "beach"]).returncode == 0
    assert run_cli(["scan", str(trip), "--db", str(db_path), "--group", "trip"]).returncode == 0
    result = EmbedVideos().call(db_path=str(db_path), group="beach", embed_frames=FakeEmbedFrames())
    beach_sql = (
        "SELECT COUNT(*) FROM frames JOIN videos ON videos.id = frames.video_id "
        "WHERE videos.video_group = ? AND frames.embedding IS NOT NULL"
    )
    assert result.videos_embedded == 1
    assert _count(db_path, beach_sql, ("beach",)) >= 1
    assert _count(db_path, beach_sql, ("trip",)) == 0


def test_missing_video_files_are_skipped(tmp_path: Path) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "kept.mp4", kind="checker", frame_count=12, fps=10.0)
    gone = videos / "gone.mp4"
    write_solid_video(path=gone, kind="circle", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    gone.unlink()
    result = EmbedVideos().call(db_path=str(db_path), embed_frames=FakeEmbedFrames())
    assert result.videos_embedded == 1
    assert result.videos_skipped == 1


def test_embed_cli_validates_batch_size_and_prints_summary(tmp_path: Path, monkeypatch, capsys) -> None:
    videos = tmp_path / "videos"
    videos.mkdir()
    write_solid_video(path=videos / "clip.mp4", kind="checker", frame_count=12, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    bad = run_cli(["embed", "--db", str(db_path), "--batch-size", "0"])
    assert bad.returncode == 1
    assert "batch-size" in bad.stderr
    fake = FakeEmbedFrames()
    monkeypatch.setattr("video_mashup.commands.embed_videos.EmbedFrames", lambda: fake)
    main(["embed", "--db", str(db_path), "--batch-size", "8"])
    captured = capsys.readouterr()
    assert "clip.mp4" in captured.out
    assert "Embedded" in captured.out
    assert fake.calls >= 1
