import subprocess
from pathlib import Path

from video_builders import patterned_frame
from video_builders import write_video


def run_cli(arguments: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["video-mashup", *arguments],
        capture_output=True,
        text=True,
    )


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
