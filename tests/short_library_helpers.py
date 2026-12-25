import os
from pathlib import Path

from one_date_helpers import clip, song
from scan_helpers import run_cli
from video_builders import patterned_frame, write_solid_video, write_video


def short_library(*, tmp_path: Path, dates: tuple[str, str]) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    short_clip(path=folder / f"{dates[0]}-clip_a.mp4")
    short_clip(path=folder / f"{dates[1]}-clip_b.mp4")
    scan(folder=folder, db_path=db_path)
    long_song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def full_library(*, tmp_path: Path) -> Path:
    db_path = tmp_path / "fingerprints.sqlite3"
    folder = tmp_path / "beach"
    folder.mkdir()
    clip(path=folder / "2024-01-02-clip_a.mp4")
    clip(path=folder / "2024-01-03-clip_b.mp4")
    scan(folder=folder, db_path=db_path)
    song(path=tmp_path / "sunset.mp4", db_path=db_path)
    return db_path


def short_clip(*, path: Path) -> None:
    write_solid_video(path=path, kind="checker", frame_count=40, fps=10.0)
    os.utime(path, (1_704_240_000, 1_704_240_000))


def long_song(*, path: Path, db_path: Path) -> None:
    frames = []
    for kind in ("checker", "stripes", "circle", "checker", "stripes"):
        frames.extend([patterned_frame(kind=kind)] * 20)
    write_video(path=path, frames=frames, fps=10.0)
    saved = run_cli(["scan-song", str(path), "--name", "sunset", "--db", str(db_path)])
    assert saved.returncode == 0, saved.stderr


def scan(*, folder: Path, db_path: Path) -> None:
    scanned = run_cli(["scan", str(folder), "--db", str(db_path), "--group", "beach"])
    assert scanned.returncode == 0, scanned.stderr
