from pathlib import Path

import cv2
import numpy as np


def patterned_frame(*, kind: str, width: int = 64, height: int = 48) -> np.ndarray:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    if kind == "checker":
        for y in range(height):
            for x in range(width):
                if ((x // 8) + (y // 8)) % 2 == 0:
                    frame[y, x] = (255, 255, 255)
        return frame
    if kind == "circle":
        frame[:] = (20, 20, 20)
        center = (width // 2, height // 2)
        radius = min(width, height) // 3
        cv2.circle(frame, center, radius, (0, 220, 255), -1)
        return frame
    if kind == "stripes":
        for y in range(height):
            if (y // 4) % 2 == 0:
                frame[y, :] = (255, 255, 255)
        return frame
    raise ValueError(kind)


def write_video(
    *,
    path,
    frames: list[np.ndarray],
    fps: float = 10.0,
) -> None:
    target = Path(path)
    write_path = target
    temporary_mp4 = None
    if target.suffix.lower() == ".webm":
        temporary_mp4 = target.with_name(target.name + ".tmp.mp4")
        write_path = temporary_mp4
    height, width = frames[0].shape[:2]
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(write_path), fourcc, fps, (width, height))
    if writer.isOpened() is False:
        raise RuntimeError(f"could not write {path}")
    for frame in frames:
        writer.write(frame)
    writer.release()
    if temporary_mp4 is not None:
        target.write_bytes(temporary_mp4.read_bytes())
        temporary_mp4.unlink()


def write_solid_video(
    *,
    path,
    kind: str,
    frame_count: int,
    fps: float = 10.0,
    width: int = 64,
    height: int = 48,
) -> None:
    frame = patterned_frame(kind=kind, width=width, height=height)
    frames = [frame] * frame_count
    write_video(path=path, frames=frames, fps=fps)


def hamming_distance(*, left: str, right: str) -> int:
    difference = int(left, 16) ^ int(right, 16)
    return difference.bit_count()
