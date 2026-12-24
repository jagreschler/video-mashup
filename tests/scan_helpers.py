import sqlite3
import subprocess
from pathlib import Path

from db_helpers import frame_rows
from db_helpers import video_rows
from video_builders import patterned_frame
from video_builders import write_video
from video_mashup.commands.sample_video_frames import SampleVideoFrames
from video_mashup.commands.scan_videos import ScanVideos


def run_cli(arguments: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["video-mashup", *arguments],
        capture_output=True,
        text=True,
    )


def scan_videos(*, folder: Path, db_path: Path, sample_fps: float = 2.0, group: str | None = None):
    scanner = ScanVideos()
    return scanner.call(folder=str(folder), sample_fps=sample_fps, db_path=str(db_path), group=group)


def count_decodes(monkeypatch) -> dict:
    calls = {"count": 0}
    real_call = SampleVideoFrames.call

    def counting(self, **kwargs):
        calls["count"] = calls["count"] + 1
        return real_call(self, **kwargs)

    monkeypatch.setattr(SampleVideoFrames, "call", counting)
    return calls


def frames_for(*, db_path: Path, marker: str) -> tuple:
    paths = {row["id"]: row["path"] for row in video_rows(db_path)}
    frames = []
    for row in frame_rows(db_path):
        if marker in paths[row["video_id"]]:
            frames.append((row["time"], row["fingerprint"]))
    return tuple(frames)


def group_for(*, db_path: Path, marker: str) -> str | None:
    connection = sqlite3.connect(db_path)
    rows = connection.execute("SELECT path, video_group FROM videos").fetchall()
    connection.close()
    for path, group in rows:
        if marker in path:
            return group
    return None


def scan_folder(*, folder: Path, db_path: Path, fps: float = 2.0) -> None:
    result = run_cli(
        ["scan", str(folder), "--fps", str(fps), "--db", str(db_path)],
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr)


def write_two_scene_video(
    *,
    path: Path,
    first: str,
    second: str,
    fps: float = 10.0,
) -> None:
    first_frame = patterned_frame(kind=first)
    second_frame = patterned_frame(kind=second)
    frames = [first_frame] * 20 + [second_frame] * 20
    write_video(path=path, frames=frames, fps=fps)
