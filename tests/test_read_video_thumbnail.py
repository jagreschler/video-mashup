from pathlib import Path

import cv2
import numpy as np
from video_builders import write_solid_video
from video_mashup.commands.read_video_thumbnail import ReadVideoThumbnail


def test_reads_jpeg_from_two_second_clip(tmp_path: Path) -> None:
    video_path = tmp_path / "beach.mp4"
    write_solid_video(path=video_path, kind="circle", frame_count=20, fps=10.0, width=320, height=180)
    reader = ReadVideoThumbnail()
    payload = reader.call(path=str(video_path), width=240)
    assert payload is not None
    frame = _decode(payload=payload)
    assert frame is not None
    height, width = frame.shape[:2]
    assert width == 240
    assert height == 135
    assert int(frame[67, 120, 1]) > 100


def test_short_clip_falls_back_to_start(tmp_path: Path) -> None:
    video_path = tmp_path / "sunset.mp4"
    write_solid_video(path=video_path, kind="stripes", frame_count=3, fps=10.0)
    reader = ReadVideoThumbnail()
    payload = reader.call(path=str(video_path))
    assert payload is not None
    frame = _decode(payload=payload)
    assert frame is not None
    assert frame.shape[1] == 64


def test_missing_file_returns_none(tmp_path: Path) -> None:
    reader = ReadVideoThumbnail()
    missing = tmp_path / "hike.mp4"
    payload = reader.call(path=str(missing))
    assert payload is None


def _decode(*, payload: bytes):
    buffer = np.frombuffer(payload, dtype=np.uint8)
    frame = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    return frame
