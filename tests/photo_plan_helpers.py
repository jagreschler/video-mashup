from pathlib import Path

import cv2
import numpy as np

from scan_helpers import scan_folder
from song_cut_helpers import save_song_cuts
from video_builders import write_solid_video
from video_mashup.value_objects.song_cuts import SongCuts


def song_photo_library(*, tmp_path: Path, cuts: tuple[float, ...], duration: float) -> tuple[Path, Path]:
    videos = tmp_path / "videos"
    videos.mkdir()
    for name in ("clip_a.mp4", "clip_b.mp4", "clip_c.mp4", "clip_d.mp4"):
        write_solid_video(path=videos / name, kind="checker", frame_count=120, fps=10.0)
    db_path = tmp_path / "fingerprints.sqlite3"
    scan_folder(folder=videos, db_path=db_path)
    song = SongCuts(
        name="beach-vibe", source_path=str(videos / "clip_a.mp4"), audio_path=None,
        duration_seconds=duration, cuts=cuts, created_at="2026-01-01T00:00:00+00:00",
    )
    save_song_cuts(db_path=db_path, song=song)
    photos = tmp_path / "photos"
    nested = photos / "nested"
    nested.mkdir(parents=True)
    write_image(path=photos / "beach.jpg", width=80, height=60)
    write_image(path=nested / "sunset.jpg", width=64, height=48)
    return db_path, photos


def write_image(*, path: Path, width: int, height: int) -> None:
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:] = (0, 180, 255)
    written = cv2.imwrite(str(path), frame)
    assert written is True
