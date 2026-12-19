from pathlib import Path

import numpy as np

from video_builders import write_video


def split_frame(*, left: tuple[int, int, int], right: tuple[int, int, int]) -> np.ndarray:
    frame = np.zeros((48, 64, 3), dtype=np.uint8)
    frame[:, :32] = left
    frame[:, 32:] = right
    return frame


def write_switch_video(
    *,
    path: Path,
    before: np.ndarray,
    after: np.ndarray,
    switch_at: float,
    fps: float,
    frame_count: int,
) -> None:
    frames = []
    for index in range(frame_count):
        time = index / fps
        if time + 0.000001 >= switch_at:
            frames.append(after)
        else:
            frames.append(before)
    write_video(path=path, frames=frames, fps=fps)
